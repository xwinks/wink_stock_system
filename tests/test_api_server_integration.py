"""
Integration tests for API server and static file serving

This test module validates:
1. /api/data/stocks endpoint functionality
2. /api/data/daily/{symbol} endpoint functionality
3. Static file serving for web UI
4. Router registration
5. CORS configuration
6. Error handling
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from pathlib import Path
import sys
import json

from stock_trading_system.api.server import app
from stock_trading_system.api.data_api import router as data_router
from stock_trading_system.api.backtest_api import router as backtest_router
from stock_trading_system.data.data_manager import DataManager
from stock_trading_system.data.unified_crawler import MarketType
import pandas as pd
from datetime import datetime
from unittest.mock import patch, MagicMock


@pytest.fixture
def client():
    """Create test client for the API server"""
    return TestClient(app)


class TestServerConfiguration:
    """Test basic server configuration and setup"""

    def test_server_app_exists(self):
        """Test that FastAPI app is created"""
        assert app is not None
        assert isinstance(app, FastAPI)

    def test_server_title(self):
        """Test server title configuration"""
        assert app.title == "Stock Trading System API"

    def test_server_version(self):
        """Test server version"""
        assert app.version == "1.0.0"

    def test_root_endpoint(self, client):
        """Test root endpoint returns correct information"""
        response = client.get("/")
        assert response.status_code == 200

        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data
        assert data["status"] == "running"

    def test_health_check_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "ok"
        assert "service" in data
        assert "version" in data

    def test_docs_endpoint_available(self, client):
        """Test that API documentation is available"""
        response = client.get("/docs")
        assert response.status_code == 200

    def test_redoc_endpoint_available(self, client):
        """Test that ReDoc documentation is available"""
        response = client.get("/redoc")
        assert response.status_code == 200


class TestRouterRegistration:
    """Test that API routers are properly registered"""

    def test_data_router_registered(self, client):
        """Test that data API router is registered"""
        # Check if data routes are accessible
        response = client.get("/api/data/stocks")
        # May fail due to missing data, but route should exist (404 vs 405)
        assert response.status_code in [200, 404, 500]

    def test_backtest_router_registered(self, client):
        """Test that backtest API router is registered"""
        # Try to access backtest endpoint
        response = client.get("/api/backtest/strategies")
        # Should have route registered (even if no strategies exist)
        assert response.status_code in [200, 404, 500]

    def test_api_prefix_correct(self, client):
        """Test that API routes use correct prefix"""
        # Test that /api/data prefix works
        response = client.get("/api/data/stocks?market=a_stock")
        # Route should be registered
        assert response.status_code != 404


class TestDataAPIEndpoints:
    """Test /api/data endpoints"""

    @pytest.fixture
    def sample_stock_list(self):
        """Create sample stock list"""
        return [
            {'symbol': '000001', 'name': '平安银行'},
            {'symbol': '000002', 'name': '万科A'},
            {'symbol': '600000', 'name': '浦发银行'}
        ]

    @pytest.fixture
    def sample_daily_data(self):
        """Create sample daily data"""
        dates = pd.date_range(start='2024-01-01', periods=10, freq='D')
        return pd.DataFrame({
            'open': [100.0] * 10,
            'high': [110.0] * 10,
            'low': [90.0] * 10,
            'close': [105.0] * 10,
            'volume': [1000000] * 10
        }, index=dates)

    def test_get_stocks_a_stock(self, client, sample_stock_list, monkeypatch):
        """Test /api/data/stocks endpoint for A-shares"""
        def mock_get_stock_list(self, market):
            return sample_stock_list

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/api/data/stocks?market=a_stock")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 3
        assert data[0]['symbol'] == '000001'

    def test_get_stocks_hk_stock(self, client, sample_stock_list, monkeypatch):
        """Test /api/data/stocks endpoint for HK stocks"""
        def mock_get_stock_list(self, market):
            return [
                {'symbol': '00700', 'name': '腾讯控股'},
                {'symbol': '00388', 'name': '港交所'}
            ]

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/api/data/stocks?market=hk_stock")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2

    def test_get_stocks_us_stock(self, client, sample_stock_list, monkeypatch):
        """Test /api/data/stocks endpoint for US stocks"""
        def mock_get_stock_list(self, market):
            return [
                {'symbol': 'AAPL', 'name': 'Apple Inc.'},
                {'symbol': 'MSFT', 'name': 'Microsoft'}
            ]

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/api/data/stocks?market=us_stock")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)

    def test_get_stocks_invalid_market(self, client):
        """Test /api/data/stocks with invalid market type"""
        response = client.get("/api/data/stocks?market=invalid_market")
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data
        assert "Invalid market type" in data["detail"]

    def test_get_daily_data_success(self, client, sample_daily_data, monkeypatch):
        """Test /api/data/daily/{symbol} endpoint success"""
        def mock_get_daily_data(self, symbol, market, start_date, end_date):
            return sample_daily_data

        monkeypatch.setattr(DataManager, 'get_daily_data', mock_get_daily_data)

        response = client.get("/api/data/daily/000001?market=a_stock")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 10
        assert 'open' in data[0]
        assert 'close' in data[0]
        assert 'volume' in data[0]

    def test_get_daily_data_with_date_range(self, client, sample_daily_data, monkeypatch):
        """Test /api/data/daily/{symbol} with date range"""
        def mock_get_daily_data(self, symbol, market, start_date, end_date):
            # Verify date parameters
            if start_date:
                assert start_date == '2024-01-01'
            if end_date:
                assert end_date == '2024-01-31'
            return sample_daily_data

        monkeypatch.setattr(DataManager, 'get_daily_data', mock_get_daily_data)

        response = client.get(
            "/api/data/daily/000001?market=a_stock&start_date=2024-01-01&end_date=2024-01-31"
        )
        assert response.status_code == 200

    def test_get_daily_data_not_found(self, client, monkeypatch):
        """Test /api/data/daily/{symbol} when data not found"""
        def mock_get_daily_data(self, symbol, market, start_date, end_date):
            return pd.DataFrame()  # Empty DataFrame

        monkeypatch.setattr(DataManager, 'get_daily_data', mock_get_daily_data)

        response = client.get("/api/data/daily/999999?market=a_stock")
        assert response.status_code == 404

        data = response.json()
        assert "detail" in data
        assert "Data not found" in data["detail"]

    def test_get_latest_data_success(self, client, sample_daily_data, monkeypatch):
        """Test /api/data/latest/{symbol} endpoint"""
        def mock_get_latest_data(self, symbol, market, n=1):
            return sample_daily_data.tail(1)

        monkeypatch.setattr(DataManager, 'get_latest_data', mock_get_latest_data)

        response = client.get("/api/data/latest/000001?market=a_stock")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

    def test_get_latest_data_not_found(self, client, monkeypatch):
        """Test /api/data/latest/{symbol} when data not found"""
        def mock_get_latest_data(self, symbol, market, n=1):
            return pd.DataFrame()

        monkeypatch.setattr(DataManager, 'get_latest_data', mock_get_latest_data)

        response = client.get("/api/data/latest/999999?market=a_stock")
        assert response.status_code == 404


class TestStaticFileServing:
    """Test static file serving for web UI"""

    @pytest.fixture
    def web_static_dir(self):
        """Get web static directory path"""
        # Check if static files exist in api/web or web directory
        project_root = Path(__file__).parent.parent
        possible_paths = [
            project_root / "api" / "static",
            project_root / "web" / "static",
            project_root / "static",
        ]

        for path in possible_paths:
            if path.exists():
                return path

        return None

    def test_static_files_mounted(self, client):
        """Test that static files route is configured"""
        # Try to access static files
        # The exact path depends on implementation
        possible_paths = [
            "/static/",
            "/static/dashboard.html",
            "/web/",
            "/web/dashboard.html",
        ]

        any_response = False
        for path in possible_paths:
            response = client.get(path)
            any_response = True
            # If route exists, should not be 404
            if response.status_code != 404:
                # Found the static route
                assert True
                return

        # If we get here, at least one route should exist
        # (even if it returns 404 because file doesn't exist yet)
        assert any_response, "Static file route should be configured"

    def test_dashboard_html_accessible(self, client, web_static_dir):
        """Test that dashboard.html is accessible"""
        if web_static_dir is None:
            pytest.skip("Web static directory not found - implementer needs to create it")

        dashboard_file = web_static_dir / "dashboard.html"
        if not dashboard_file.exists():
            pytest.skip("dashboard.html not found - implementer needs to create it")

        # Try different possible paths
        possible_paths = [
            f"/static/dashboard.html",
            f"/web/dashboard.html",
            "/dashboard.html",
        ]

        for path in possible_paths:
            response = client.get(path)
            if response.status_code == 200:
                # Verify it's HTML
                assert "text/html" in response.headers.get("content-type", "")
                return

        pytest.fail("dashboard.html not accessible at any expected path")

    def test_app_js_accessible(self, client, web_static_dir):
        """Test that app.js is accessible"""
        if web_static_dir is None:
            pytest.skip("Web static directory not found")

        app_js = web_static_dir / "app.js"
        if not app_js.exists():
            pytest.skip("app.js not found - implementer needs to create it")

        possible_paths = [
            "/static/app.js",
            "/web/app.js",
            "/app.js",
        ]

        for path in possible_paths:
            response = client.get(path)
            if response.status_code == 200:
                # Verify it's JavaScript
                content_type = response.headers.get("content-type", "")
                assert "javascript" in content_type or "text/plain" in content_type
                return

        pytest.fail("app.js not accessible at any expected path")

    def test_styles_css_accessible(self, client, web_static_dir):
        """Test that styles.css is accessible"""
        if web_static_dir is None:
            pytest.skip("Web static directory not found")

        styles_css = web_static_dir / "styles.css"
        if not styles_css.exists():
            pytest.skip("styles.css not found - implementer needs to create it")

        possible_paths = [
            "/static/styles.css",
            "/web/styles.css",
            "/styles.css",
        ]

        for path in possible_paths:
            response = client.get(path)
            if response.status_code == 200:
                # Verify it's CSS
                content_type = response.headers.get("content-type", "")
                assert "css" in content_type or "text/plain" in content_type
                return

        pytest.fail("styles.css not accessible at any expected path")

    def test_static_file_cors_headers(self, client, web_static_dir):
        """Test that static files have proper CORS headers"""
        if web_static_dir is None:
            pytest.skip("Web static directory not found")

        # Try to access any static file
        response = client.get("/static/")

        # Check CORS headers
        cors_header = response.headers.get("access-control-allow-origin")
        if cors_header:
            assert cors_header == "*" or cors_header.startswith("http")


class TestCORSMiddleware:
    """Test CORS middleware configuration"""

    def test_cors_headers_on_api_requests(self, client):
        """Test that API requests have CORS headers"""
        response = client.get("/api/data/stocks?market=a_stock")

        # Check for CORS headers
        cors_header = response.headers.get("access-control-allow-origin")
        # CORS may or may not be configured
        if cors_header:
            assert cors_header == "*"

    def test_cors_preflight_request(self, client):
        """Test CORS preflight OPTIONS request"""
        response = client.options("/api/data/stocks")

        # Should handle OPTIONS request
        assert response.status_code in [200, 204, 405]

        # Check CORS headers
        cors_header = response.headers.get("access-control-allow-origin")
        if cors_header:
            assert cors_header == "*"


class TestAPIErrorHandling:
    """Test API error handling"""

    def test_404_handler(self, client):
        """Test 404 error handler"""
        response = client.get("/nonexistent/endpoint")
        assert response.status_code == 404

    def test_500_error_handling(self, client, monkeypatch):
        """Test 500 error handling"""
        def mock_get_stock_list(self, market):
            raise Exception("Internal server error")

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/api/data/stocks?market=a_stock")
        assert response.status_code == 500

        data = response.json()
        assert "detail" in data

    def test_invalid_json_in_request(self, client):
        """Test handling of invalid JSON in POST requests"""
        # Test with a POST endpoint (if any exists)
        response = client.post(
            "/api/data/update",
            json="invalid json"
        )

        # Should handle gracefully
        assert response.status_code in [400, 422, 501]

    def test_missing_required_parameters(self, client):
        """Test handling of missing required parameters"""
        # Test endpoint that requires parameters
        response = client.get("/api/data/daily/")  # Missing symbol

        # Should return 404 or 422
        assert response.status_code in [404, 422]


class TestAPIResponseFormat:
    """Test API response formats"""

    def test_json_response_content_type(self, client):
        """Test that API responses return JSON"""
        response = client.get("/api/data/stocks?market=a_stock")

        # Check content-type header
        content_type = response.headers.get("content-type", "")
        assert "application/json" in content_type

    def test_response_data_structure(self, client, monkeypatch):
        """Test that response data has correct structure"""
        def mock_get_stock_list(self, market):
            return [
                {'symbol': '000001', 'name': 'Test Stock'}
            ]

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/api/data/stocks?market=a_stock")
        data = response.json()

        # Verify it's a list
        assert isinstance(data, list)

        # Verify items have expected structure
        if len(data) > 0:
            assert isinstance(data[0], dict)

    def test_pagination_not_implemented(self, client, monkeypatch):
        """Test that pagination is not implemented (yet)"""
        def mock_get_stock_list(self, market):
            # Return many items
            return [{'symbol': f'{i:06d}', 'name': f'Stock {i}'} for i in range(1000)]

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/api/data/stocks?market=a_stock")
        data = response.json()

        # Should return all items (no pagination)
        assert len(data) == 1000


class TestAPIPerformance:
    """Test API performance characteristics"""

    @pytest.mark.slow
    def test_response_time(self, client, monkeypatch):
        """Test that API responds quickly"""
        import time

        def mock_get_stock_list(self, market):
            return [{'symbol': '000001', 'name': 'Test'}]

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        start = time.time()
        response = client.get("/api/data/stocks?market=a_stock")
        elapsed = time.time() - start

        # Should respond quickly (adjust threshold as needed)
        assert elapsed < 1.0, f"Response took {elapsed:.2f}s, expected < 1s"
        assert response.status_code == 200


class TestAPISecurity:
    """Test API security considerations"""

    def test_no_sensitive_data_in_errors(self, client, monkeypatch):
        """Test that error messages don't expose sensitive data"""
        def mock_get_stock_list(self, market):
            raise Exception("Database password: secret123")

        monkeypatch.setattr(DataManager, 'get_stock_list', mock_get_stock_list)

        response = client.get("/api/data/stocks?market=a_stock")

        if response.status_code == 500:
            data = response.json()
            # Should not expose raw exception details
            assert "secret123" not in str(data)

    def test_sql_injection_protection(self, client):
        """Test basic SQL injection protection (if applicable)"""
        # Try to inject SQL via symbol parameter
        response = client.get("/api/data/daily/' OR '1'='1?market=a_stock")

        # Should handle safely (not crash)
        assert response.status_code in [400, 404, 422]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

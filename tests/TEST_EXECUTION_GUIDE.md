# Test Execution Guide

## Overview
This guide provides instructions for running all tests created to verify the implementation changes in the Stock Trading System.

---

## Test Files Created

### 1. pyproject.toml and UV Tests
**File:** `test_pyproject_uv.py`
**Purpose:** Validate pyproject.toml configuration and UV package manager setup
**Tests:** 15+ test cases covering TOML validation, dependencies, and UV compatibility

### 2. Parquet Loading Tests
**File:** `test_loader_parquet.py`
**Purpose:** Test Parquet file loading functionality in data/loader.py
**Tests:** 20+ test cases covering Parquet loading, validation, error handling, and performance

### 3. Unified Crawler --all Flag Tests
**File:** `test_unified_crawler_all_flag.py`
**Purpose:** Test the --all CLI parameter in unified_crawler.py
**Tests:** 15+ test cases covering batch download, market handling, and integration

### 4. API Server Integration Tests
**File:** `test_api_server_integration.py`
**Purpose:** Test API endpoints and static file serving
**Tests:** 25+ test cases covering endpoints, static files, CORS, and error handling

### 5. Manual Testing Guide
**File:** `MANUAL_TESTING_GUIDE.md`
**Purpose:** Step-by-step manual testing procedures for the web UI
**Tests:** 20 detailed test cases with expected results

---

## Prerequisites

### Install Test Dependencies
```bash
# Navigate to project root
cd /Users/wink/Desktop/my_ai_agent/stock_trading_system

# Install UV package manager (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sync dependencies
uv sync

# Install test dependencies
uv add --dev pytest pytest-cov pytest-mock
```

### Verify Test Setup
```bash
# Check pytest is installed
uv run pytest --version

# Run a simple test to verify setup
uv run pytest tests/test_pyproject_uv.py::TestPyprojectToml::test_pyproject_toml_exists -v
```

---

## Running Tests

### Run All Tests
```bash
# Run all tests
uv run pytest tests/ -v

# Run with coverage report
uv run pytest tests/ --cov=stock_trading_system --cov-report=html
```

### Run Specific Test Files
```bash
# Test pyproject.toml and UV
uv run pytest tests/test_pyproject_uv.py -v

# Test Parquet loading
uv run pytest tests/test_loader_parquet.py -v

# Test unified crawler --all flag
uv run pytest tests/test_unified_crawler_all_flag.py -v

# Test API server integration
uv run pytest tests/test_api_server_integration.py -v
```

### Run Specific Test Classes or Methods
```bash
# Run only pyproject.toml validation tests
uv run pytest tests/test_pyproject_uv.py::TestPyprojectToml -v

# Run only Parquet loading tests
uv run pytest tests/test_loader_parquet.py::TestDataLoaderParquet -v

# Run only API tests
uv run pytest tests/test_api_server_integration.py::TestAPIEndpoints -v

# Run a single test
uv run pytest tests/test_pyproject_uv.py::TestPyprojectToml::test_pyproject_toml_exists -v
```

### Run Tests by Marker
```bash
# Run only slow tests (marked with @pytest.mark.slow)
uv run pytest -m slow -v

# Skip slow tests
uv run pytest -m "not slow" -v

# Run only integration tests
uv run pytest -m integration -v
```

---

## Expected Results for Each Test

### 1. test_pyproject_uv.py

#### Expected Test Results:
- **test_pyproject_toml_exists:** PASS - pyproject.toml must be in project root
- **test_pyproject_toml_valid_toml:** PASS - File must be valid TOML format
- **test_pyproject_toml_required_sections:** PASS - Must have [project] section with name, version, dependencies
- **test_pyproject_toml_required_dependencies:** PASS - Must include pandas, numpy, fastapi, uvicorn, pyarrow
- **test_pyproject_toml_uv_config:** PASS - UV configuration section should exist
- **test_python_version_specified:** PASS - requires-python must be specified

#### Common Issues:
- **FAIL:** pyproject.toml not created yet → Implementer needs to create it
- **FAIL:** Missing required dependencies → Add pandas, numpy, fastapi, uvicorn, pyarrow to dependencies
- **FAIL:** Invalid TOML → Check syntax in pyproject.toml

#### Success Criteria:
- All tests PASS
- pyproject.toml is valid and contains all required dependencies
- UV configuration is present

---

### 2. test_loader_parquet.py

#### Expected Test Results:
- **test_load_parquet_basic:** PASS - Can load .parquet files
- **test_load_parquet_with_date_index:** PASS - Date index works with Parquet
- **test_parquet_data_validation:** PASS - Data validation works with Parquet format
- **test_parquet_with_indicators:** PASS - Can add technical indicators to Parquet data
- **test_parquet_file_not_found:** PASS - Proper error handling for missing files
- **test_parquet_missing_required_columns:** PASS - Validates required columns in Parquet

#### Common Issues:
- **FAIL:** Parquet loading not implemented → Implementer needs to add Parquet support
- **FAIL:** CSV methods still exist → This is expected if CSV support is being removed
- **FAIL:** pyarrow not installed → Add pyarrow to dependencies

#### Success Criteria:
- All Parquet loading tests PASS
- DataLoader successfully loads .parquet files
- Data validation works correctly with Parquet format
- Error handling is appropriate

---

### 3. test_unified_crawler_all_flag.py

#### Expected Test Results:
- **test_all_flag_in_stock_list_retrieval:** PASS - 'all' filter parameter works
- **test_a_stock_all_filter:** PASS - A-share stock list retrieval with 'all' works
- **test_hk_stock_all_filter:** PASS - HK stock list retrieval with 'all' works
- **test_us_stock_all_filter:** PASS - US stock list retrieval with 'all' works
- **test_batch_fetch_with_all_stocks:** PASS - Batch fetching works with all stocks
- **test_all_flag_with_market_parameter:** PASS - --all works with different market types

#### Common Issues:
- **FAIL:** 'all' parameter not recognized → Implementer needs to add --all flag support
- **FAIL:** Batch download logic not working → Check batch_fetch implementation
- **FAIL:** Market parameter handling broken → Verify market type conversion

#### Success Criteria:
- All --all flag tests PASS
- Stock list retrieval accepts 'all' as index_filter
- Batch fetching works correctly
- All market types support 'all' filter

---

### 4. test_api_server_integration.py

#### Expected Test Results:
- **test_server_app_exists:** PASS - FastAPI app is created
- **test_root_endpoint:** PASS - Root endpoint returns server info
- **test_data_router_registered:** PASS - Data API routes are accessible
- **test_get_stocks_a_stock:** PASS - Can get A-stock list via API
- **test_get_daily_data_success:** PASS - Can get daily data via API
- **test_static_files_mounted:** PASS - Static file route is configured
- **test_dashboard_html_accessible:** PASS - dashboard.html is served
- **test_app_js_accessible:** PASS - app.js is served
- **test_styles_css_accessible:** PASS - styles.css is served

#### Common Issues:
- **FAIL:** API routes not accessible → Check router registration in server.py
- **FAIL:** Static files not found → Verify static mount configuration
- **FAIL:** dashboard.html not accessible → Implementer needs to create web UI files
- **FAIL:** CORS errors → Check CORS middleware configuration

#### Success Criteria:
- All API endpoint tests PASS
- Static files are served correctly
- CORS is configured properly
- Web UI files are accessible

---

### 5. MANUAL_TESTING_GUIDE.md

#### Expected Results:
Each of the 20 test cases should be executed manually with documented results.

#### Common Issues:
- Web UI files not created → Implementer needs to create dashboard.html, app.js, styles.css
- Static serving not configured → Check FastAPI static mounts
- API integration broken → Verify frontend calls correct endpoints

#### Success Criteria:
- All 20 test cases completed
- Web UI functions correctly
- No console errors
- Responsive design works

---

## Test Execution Workflow

### Phase 1: Pre-Implementation Testing (Baseline)
**Purpose:** Establish baseline before implementation
```bash
# Run all tests to see current state
uv run pytest tests/ -v --tb=short > pre_implementation_results.txt

# Most tests will FAIL at this stage - this is expected
```

### Phase 2: Implementation Testing (Iterative)
**Purpose:** Test as implementation progresses
```bash
# Test after creating pyproject.toml
uv run pytest tests/test_pyproject_uv.py -v

# Test after implementing Parquet loading
uv run pytest tests/test_loader_parquet.py -v

# Test after adding --all flag
uv run pytest tests/test_unified_crawler_all_flag.py -v

# Test after API server changes
uv run pytest tests/test_api_server_integration.py -v
```

### Phase 3: Post-Implementation Testing (Validation)
**Purpose:** Verify all changes work together
```bash
# Run all tests
uv run pytest tests/ -v

# Generate coverage report
uv run pytest tests/ --cov=stock_trading_system --cov-report=html

# Run manual testing guide
# Open MANUAL_TESTING_GUIDE.md and follow each test case
```

### Phase 4: Regression Testing
**Purpose:** Ensure existing tests still pass
```bash
# Run existing tests to verify no breakage
uv run pytest tests/test_loader.py -v
uv run pytest tests/test_unified_crawler.py -v
uv run pytest tests/test_data_api.py -v
```

---

## Interpreting Test Results

### Pass/Fail Indicators
- **PASSED (✓):** Test successful, implementation correct
- **FAILED (✗):** Test failed, implementation needs work
- **SKIPPED (⊘):** Test not run (missing dependency, etc.)
- **XFAILED:** Expected failure (test marked with xfail)

### Common Exit Codes
- **0:** All tests passed
- **1:** Some tests failed
- **2:** Test execution interrupted (Ctrl+C)
- **5:** No tests collected

### Understanding Output
```
tests/test_pyproject_uv.py::TestPyprojectToml::test_pyproject_toml_exists PASSED [100%]
tests/test_pyproject_uv.py::TestPyprojectToml::test_pyproject_toml_valid_toml FAILED
```

The percentage shows progress through the test suite.

---

## Troubleshooting

### Issue: Tests Not Found
```bash
# Verify test files are in correct location
ls -la tests/test_*.py

# Check pytest can find tests
uv run pytest --collect-only tests/
```

### Issue: Import Errors
```bash
# Verify Python path
uv run python -c "import stock_trading_system; print(stock_trading_system.__file__)"

# Install package in development mode
uv sync
```

### Issue: Missing Dependencies
```bash
# Install missing test dependencies
uv add --dev pytest pytest-cov pytest-mock

# Check installed packages
uv pip list
```

### Issue: UV Command Not Found
```bash
# Install UV
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or use pip
pip install uv
```

---

## Continuous Integration

### GitHub Actions Example
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Install UV
        run: curl -LsSf https://astral.sh/uv/install.sh | sh
      - name: Install dependencies
        run: uv sync
      - name: Run tests
        run: uv run pytest tests/ -v --cov=stock_trading_system
```

### Pre-Commit Hook
```bash
# Create .git/hooks/pre-commit
#!/bin/bash
uv run pytest tests/ -q
```

---

## Test Coverage Goals

### Target Coverage Metrics:
- **Overall Coverage:** >80%
- **New Code Coverage:** >90%
- **Critical Paths:** 100%

### Generate Coverage Report:
```bash
# HTML report
uv run pytest tests/ --cov=stock_trading_system --cov-report=html

# Terminal report
uv run pytest tests/ --cov=stock_trading_system --cov-report=term-missing

# XML report (for CI)
uv run pytest tests/ --cov=stock_trading_system --cov-report=xml
```

---

## Next Steps After Testing

### If All Tests Pass:
1. ✓ Code is ready for review
2. ✓ Documentation can be finalized
3. ✓ Merge to main branch
4. ✓ Deploy to production

### If Tests Fail:
1. ✗ Review failure details
2. ✗ Fix implementation issues
3. ✗ Re-run failed tests
4. ✗ Repeat until all pass

### Test Maintenance:
- Update tests when requirements change
- Add new tests for new features
- Remove obsolete tests
- Keep test data fresh

---

## Contact and Support

For questions about these tests:
- Review the test file docstrings
- Check pytest documentation: https://docs.pytest.org/
- Consult project README
- Contact test engineer

---

## Appendix: Test Matrix

| Test File | Test Classes | Tests | Markers | Dependencies |
|-----------|--------------|-------|---------|--------------|
| test_pyproject_uv.py | 5 | 15+ | slow | tomli, subprocess |
| test_loader_parquet.py | 4 | 20+ | slow | pandas, pyarrow |
| test_unified_crawler_all_flag.py | 6 | 15+ | slow | unittest.mock |
| test_api_server_integration.py | 9 | 25+ | slow | fastapi.testclient |
| MANUAL_TESTING_GUIDE.md | N/A | 20 | N/A | Manual testing |

**Total Automated Tests:** 75+
**Total Manual Tests:** 20
**Grand Total:** 95+ tests

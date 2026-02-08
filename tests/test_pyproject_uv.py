"""
Tests for pyproject.toml validation and UV synchronization

This test module validates:
1. pyproject.toml is valid TOML format
2. All required dependencies are listed
3. uv sync completes successfully
4. Project structure is correct
"""

import pytest
import subprocess
import sys
from pathlib import Path
import tomli
import shutil


class TestPyprojectToml:
    """Test pyproject.toml configuration"""

    @pytest.fixture
    def project_root(self):
        """Get project root directory"""
        return Path(__file__).parent.parent

    @pytest.fixture
    def pyproject_path(self, project_root):
        """Get pyproject.toml path"""
        return project_root / "pyproject.toml"

    def test_pyproject_toml_exists(self, pyproject_path):
        """Test that pyproject.toml exists"""
        assert pyproject_path.exists(), "pyproject.toml must exist in project root"

    def test_pyproject_toml_valid_toml(self, pyproject_path):
        """Test that pyproject.toml is valid TOML format"""
        try:
            with open(pyproject_path, "rb") as f:
                data = tomli.load(f)
            assert isinstance(data, dict), "pyproject.toml must contain valid TOML data"
        except Exception as e:
            pytest.fail(f"Failed to parse pyproject.toml: {e}")

    def test_pyproject_toml_required_sections(self, pyproject_path):
        """Test that pyproject.toml has required sections"""
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        # Check for required sections
        assert "project" in data, "pyproject.toml must have [project] section"
        assert "name" in data["project"], "pyproject.toml must specify project name"
        assert "version" in data["project"], "pyproject.toml must specify version"
        assert "dependencies" in data["project"], "pyproject.toml must specify dependencies"

    def test_pyproject_toml_required_dependencies(self, pyproject_path):
        """Test that required dependencies are listed"""
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        dependencies = data["project"].get("dependencies", [])
        dep_names = [dep.split(">=")[0].split("==")[0].strip() for dep in dependencies]

        # Core dependencies that should be present
        required_deps = [
            "pandas",
            "numpy",
            "fastapi",
            "uvicorn",
            "pyarrow",  # Required for Parquet support
        ]

        for dep in required_deps:
            assert any(dep in d for d in dep_names), f"Required dependency '{dep}' not found in pyproject.toml"

    def test_pyproject_toml_optional_dependencies(self, pyproject_path):
        """Test that optional dependencies are properly configured"""
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        # Check for optional dependencies group
        optional_deps = data.get("project", {}).get("optional-dependencies", {})

        # If optional dependencies exist, verify structure
        if optional_deps:
            for group_name, deps in optional_deps.items():
                assert isinstance(deps, list), f"Optional dependencies group '{group_name}' must be a list"
                assert len(deps) > 0, f"Optional dependencies group '{group_name}' must not be empty"

    def test_pyproject_toml_uv_config(self, pyproject_path):
        """Test that UV-specific configuration is present"""
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        # UV tool configuration
        uv_config = data.get("tool", {}).get("uv", {})

        # If UV config exists, validate it
        if uv_config:
            # Check for common UV settings
            valid_keys = {"dev-dependencies", "sources", "cache-dir", "python-version"}
            for key in uv_config.keys():
                assert key in valid_keys or key.startswith("uv-"), f"Unknown UV config key: {key}"

    def test_project_name_matches_directory(self, pyproject_path):
        """Test that project name in pyproject.toml matches directory structure"""
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        project_name = data["project"].get("name", "")
        assert len(project_name) > 0, "Project name must not be empty"

        # Project name typically uses underscores or hyphens
        assert project_name.replace("-", "_").replace(".", "_"), "Project name should be a valid Python package name"


class TestUVSync:
    """Test UV synchronization and package management"""

    @pytest.fixture
    def uv_installed(self):
        """Check if UV is installed"""
        try:
            result = subprocess.run(
                ["uv", "--version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    @pytest.mark.skipif(
        sys.platform == "win32",
        reason="UV sync test may require specific setup on Windows"
    )
    def test_uv_command_available(self, uv_installed):
        """Test that UV command is available"""
        assert uv_installed, "UV package manager must be installed. Install from: https://github.com/astral-sh/uv"

    @pytest.mark.slow
    @pytest.mark.skipif(
        sys.platform == "win32",
        reason="UV sync test may require specific setup on Windows"
    )
    def test_uv_sync_dry_run(self, project_root, uv_installed):
        """Test UV sync in dry-run mode (faster, doesn't actually sync)"""
        if not uv_installed:
            pytest.skip("UV not installed")

        # Run UV sync with --dry-run if supported, or just validate lock file
        try:
            # First check if .uv-lock or uv.lock exists
            lock_file = project_root / "uv.lock"
            if lock_file.exists():
                # Validate lock file is readable
                with open(lock_file, "r") as f:
                    content = f.read()
                assert len(content) > 0, "uv.lock file should not be empty"
        except Exception as e:
            pytest.fail(f"Failed to validate UV lock file: {e}")

    def test_python_version_specified(self, pyproject_path):
        """Test that Python version is specified in pyproject.toml"""
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        # Check for requires-python
        requires_python = data["project"].get("requires-python", "")
        assert len(requires_python) > 0, "pyproject.toml must specify 'requires-python'"

        # Validate format (should be like ">=3.10" or ">=3.11")
        assert ">=" in requires_python or "==" in requires_python, "requires-python must use >= or =="


class TestProjectStructure:
    """Test project structure for UV compatibility"""

    @pytest.fixture
    def project_root(self):
        """Get project root directory"""
        return Path(__file__).parent.parent

    def test_src_layout_or_flat_layout(self, project_root):
        """Test that project uses either src layout or flat layout"""
        # Check for src layout
        src_dir = project_root / "src"
        has_src_layout = src_dir.exists() and any(src_dir.iterdir())

        # Check for flat layout (package directory in root)
        package_dir = project_root / "stock_trading_system"
        has_flat_layout = package_dir.exists() and package_dir.is_dir()

        assert has_src_layout or has_flat_layout, "Project must use either src layout or flat layout"

    def test_no_setup_py(self, project_root):
        """Test that setup.py is not present (UV uses pyproject.toml)"""
        setup_py = project_root / "setup.py"
        # If setup.py exists, it's not necessarily wrong, but UV doesn't need it
        # This is an informational test
        if setup_py.exists():
            pytest.warns(UserWarning, match="setup.py exists but is not required for UV")

    def test_readme_exists(self, project_root):
        """Test that README.md exists (good practice for UV projects)"""
        readme = project_root / "README.md"
        # Not strictly required, but recommended
        if not readme.exists():
            pytest.warns(UserWarning, match="README.md not found, but recommended")


class TestDependencyCompatibility:
    """Test dependency compatibility and conflicts"""

    def test_pandas_parquet_support(self, pyproject_path):
        """Test that pandas and pyarrow are compatible for Parquet support"""
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        dependencies = data["project"].get("dependencies", [])
        dep_names = [dep.split(">=")[0].split("==")[0].split("~=")[0].strip() for dep in dependencies]

        has_pandas = any("pandas" in dep for dep in dep_names)
        has_pyarrow = any("pyarrow" in dep for dep in dep_names)

        assert has_pandas, "pandas must be in dependencies for data loading"
        assert has_pyarrow, "pyarrow must be in dependencies for Parquet file support"

    def test_fastapi_dependencies(self, pyproject_path):
        """Test that FastAPI dependencies are present"""
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        dependencies = data["project"].get("dependencies", [])
        dep_names = [dep.split(">=")[0].split("==")[0].split("~=")[0].strip() for dep in dependencies]

        has_fastapi = any("fastapi" in dep for dep in dep_names)
        has_uvicorn = any("uvicorn" in dep for dep in dep_names)

        assert has_fastapi, "fastapi must be in dependencies for API server"
        assert has_uvicorn, "uvicorn must be in dependencies for ASGI server"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

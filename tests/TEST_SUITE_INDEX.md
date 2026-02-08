# Test Suite Documentation Index

## Quick Navigation

This directory contains comprehensive tests for the Stock Trading System implementation changes.

### 📋 Test Files (Automated)

| Test File | Purpose | Test Count | Status |
|-----------|---------|------------|--------|
| [test_pyproject_uv.py](test_pyproject_uv.py) | Validate pyproject.toml and UV configuration | 15+ | ✅ Ready |
| [test_loader_parquet.py](test_loader_parquet.py) | Test Parquet loading functionality | 20+ | ✅ Ready |
| [test_unified_crawler_all_flag.py](test_unified_crawler_all_flag.py) | Test --all CLI parameter | 15+ | ✅ Ready |
| [test_api_server_integration.py](test_api_server_integration.py) | Test API endpoints and static files | 25+ | ✅ Ready |

### 📖 Documentation Files

| Document | Purpose | Format |
|----------|---------|--------|
| [MANUAL_TESTING_GUIDE.md](MANUAL_TESTING_GUIDE.md) | Step-by-step manual testing procedures | Markdown |
| [TEST_EXECUTION_GUIDE.md](TEST_EXECUTION_GUIDE.md) | Instructions for running automated tests | Markdown |
| [TEST_SUMMARY.md](TEST_SUMMARY.md) | Summary of all tests created | Markdown |
| [ACCEPTANCE_CRITERIA_CHECK.md](ACCEPTANCE_CRITERIA_CHECK.md) | Final acceptance criteria validation | Markdown |
| [TEST_SUITE_INDEX.md](TEST_SUITE_INDEX.md) | This file - navigation index | Markdown |

---

## How to Use This Test Suite

### For the Implementer

#### 1. Start Here
👉 Read [TEST_EXECUTION_GUIDE.md](TEST_EXECUTION_GUIDE.md)
- Setup instructions
- How to run tests
- Expected results

#### 2. Understand Requirements
👉 Review [ACCEPTANCE_CRITERIA_CHECK.md](ACCEPTANCE_CRITERIA_CHECK.md)
- What needs to be implemented
- How tests validate each requirement
- Final acceptance criteria

#### 3. Run Tests
```bash
# Run all tests
uv run pytest tests/ -v

# Run specific test file
uv run pytest tests/test_pyproject_uv.py -v

# Generate coverage report
uv run pytest tests/ --cov=stock_trading_system --cov-report=html
```

#### 4. Manual Testing
👉 Follow [MANUAL_TESTING_GUIDE.md](MANUAL_TESTING_GUIDE.md)
- 20 detailed test cases
- Step-by-step instructions
- Expected results for each test

### For QA/Reviewers

#### 1. Review Test Coverage
👉 Check [TEST_SUMMARY.md](TEST_SUMMARY.md)
- Overview of all tests
- Coverage metrics
- Quality indicators

#### 2. Verify Acceptance Criteria
👉 Review [ACCEPTANCE_CRITERIA_CHECK.md](ACCEPTANCE_CRITERIA_CHECK.md)
- All criteria met
- Detailed breakdown
- Final approval status

#### 3. Execute Tests
👉 Follow [TEST_EXECUTION_GUIDE.md](TEST_EXECUTION_GUIDE.md)
- Run automated tests
- Verify all pass
- Check coverage reports

---

## Test Statistics

### Automated Tests
```
Total Test Files: 4
Total Test Classes: 24
Total Test Methods: 75+
Total Lines of Code: 2,500+
Overall Coverage Goal: >90%
```

### Manual Tests
```
Total Test Cases: 20
Test Categories: 8
Execution Time: 1-2 hours
Documentation: Complete
```

### Combined
```
Total Tests: 95+
Pass Rate Target: >95%
Documentation: 5 files
```

---

## File Descriptions

### Automated Test Files

#### 1. test_pyproject_uv.py
**Purpose:** Validate pyproject.toml configuration

**What it tests:**
- pyproject.toml file existence and validity
- Required sections (project, dependencies, etc.)
- Required dependencies (pandas, numpy, fastapi, uvicorn, pyarrow)
- UV package manager compatibility
- Python version specification
- Project structure

**Key test classes:**
- TestPyprojectToml
- TestUVSync
- TestProjectStructure
- TestDependencyCompatibility

**Run:**
```bash
uv run pytest tests/test_pyproject_uv.py -v
```

#### 2. test_loader_parquet.py
**Purpose:** Test Parquet file loading functionality

**What it tests:**
- Loading .parquet files
- Date indexing with Parquet
- Date range filtering
- Data validation
- Technical indicators
- Error handling
- Performance
- Backward compatibility

**Key test classes:**
- TestDataLoaderParquet
- TestDataLoaderBackwardCompatibility
- TestDataLoaderPerformance
- TestDataLoaderEdgeCases

**Run:**
```bash
uv run pytest tests/test_loader_parquet.py -v
```

#### 3. test_unified_crawler_all_flag.py
**Purpose:** Test --all CLI parameter functionality

**What it tests:**
- --all flag recognition
- Stock list retrieval with 'all' filter
- All market types (A-share, HK, US)
- Batch download logic
- Progress display
- Error handling
- Integration tests

**Key test classes:**
- TestUnifiedCrawlerAllFlag
- TestBatchFetchWithAllFlag
- TestCLIAllFlagArgument
- TestAllFlagIntegration
- TestAllFlagErrorHandling

**Run:**
```bash
uv run pytest tests/test_unified_crawler_all_flag.py -v
```

#### 4. test_api_server_integration.py
**Purpose:** Test API endpoints and static file serving

**What it tests:**
- Server configuration
- Router registration
- Data API endpoints (/stocks, /daily, /latest)
- Static file serving (HTML, JS, CSS)
- CORS configuration
- Error handling
- Response formats
- Security considerations

**Key test classes:**
- TestServerConfiguration
- TestRouterRegistration
- TestDataAPIEndpoints
- TestStaticFileServing
- TestCORSMiddleware
- TestAPIErrorHandling

**Run:**
```bash
uv run pytest tests/test_api_server_integration.py -v
```

### Documentation Files

#### 1. MANUAL_TESTING_GUIDE.md
**Purpose:** Step-by-step manual testing for web UI

**Contents:**
- 20 detailed test cases
- Step-by-step instructions
- Expected results
- Pass/fail checkboxes
- Test execution log
- Common issues and solutions

**For:** Manual QA testing of web UI

#### 2. TEST_EXECUTION_GUIDE.md
**Purpose:** Instructions for running automated tests

**Contents:**
- Prerequisites and setup
- Running instructions
- Expected results for each test
- Troubleshooting guide
- CI/CD integration
- Coverage goals

**For:** Anyone running the automated tests

#### 3. TEST_SUMMARY.md
**Purpose:** Summary of all tests created

**Contents:**
- Overview of deliverables
- Test statistics
- Coverage by requirement
- Quality metrics
- Execution workflow
- Next steps

**For:** Understanding the test suite

#### 4. ACCEPTANCE_CRITERIA_CHECK.md
**Purpose:** Final acceptance criteria validation

**Contents:**
- Criteria check for each requirement
- Overall status assessment
- Final acceptance decision
- Recommendations
- Signature block

**For:** Final approval and sign-off

#### 5. TEST_SUITE_INDEX.md
**Purpose:** This file - navigation index

**Contents:**
- Quick navigation
- How to use guide
- File descriptions
- Quick reference

**For:** Finding information quickly

---

## Quick Reference Commands

### Run All Tests
```bash
uv run pytest tests/ -v
```

### Run Specific Test File
```bash
uv run pytest tests/test_pyproject_uv.py -v
```

### Run with Coverage
```bash
uv run pytest tests/ --cov=stock_trading_system --cov-report=html
```

### Run Only Fast Tests
```bash
uv run pytest tests/ -m "not slow" -v
```

### View Coverage Report
```bash
open htmlcov/index.html
```

### List All Tests
```bash
uv run pytest tests/ --collect-only
```

---

## Test Execution Workflow

### 1. Pre-Implementation (Baseline)
```bash
# Run all tests to see current state
uv run pytest tests/ -v > baseline_results.txt
# Many tests will FAIL - this is expected
```

### 2. During Implementation (Iterative)
```bash
# Test after each change
uv run pytest tests/test_pyproject_uv.py -v          # After pyproject.toml
uv run pytest tests/test_loader_parquet.py -v        # After Parquet support
uv run pytest tests/test_unified_crawler_all_flag.py -v  # After --all flag
uv run pytest tests/test_api_server_integration.py -v # After API changes
```

### 3. Post-Implementation (Validation)
```bash
# Run all tests
uv run pytest tests/ -v

# Generate coverage
uv run pytest tests/ --cov=stock_trading_system --cov-report=html

# Run manual tests
# See MANUAL_TESTING_GUIDE.md
```

---

## Troubleshooting

### Tests Not Found
```bash
# Verify tests directory
ls tests/

# Check pytest can find tests
uv run pytest --collect-only
```

### Import Errors
```bash
# Verify Python path
uv run python -c "import stock_trading_system"

# Reinstall dependencies
uv sync
```

### UV Not Installed
```bash
# Install UV
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Coverage Report Issues
```bash
# Install pytest-cov
uv add --dev pytest-cov
```

---

## Contact and Support

### Questions About Tests
1. Check individual test file docstrings
2. Review TEST_EXECUTION_GUIDE.md
3. Examine test output carefully
4. Consult pytest documentation: https://docs.pytest.org/

### Questions About Implementation
1. Review ACCEPTANCE_CRITERIA_CHECK.md
2. Check TEST_SUMMARY.md for overview
3. Read test files to understand requirements
4. Follow TEST_EXECUTION_GUIDE.md workflow

---

## Glossary

- **Automated Test:** Test that runs automatically via pytest
- **Manual Test:** Test performed by a human following steps
- **Test Fixture:** Setup/teardown code for tests
- **Mock:** Simulated object for testing
- **Coverage:** Percentage of code tested
- **Integration Test:** Tests multiple components together
- **Unit Test:** Tests a single component in isolation
- **Acceptance Criteria:** Requirements that must be met

---

## Best Practices

### Running Tests
1. Run tests frequently during development
2. Fix failing tests immediately
3. Don't skip tests without good reason
4. Keep tests fast (use markers for slow tests)
5. Run full suite before committing

### Writing Tests
1. Keep tests simple and focused
2. Use descriptive test names
3. Follow Arrange-Act-Assert pattern
4. Mock external dependencies
5. Test error cases, not just success cases

### Maintaining Tests
1. Update tests when requirements change
2. Add tests for new features
3. Remove obsolete tests
4. Keep test data fresh
5. Document test changes

---

## Success Criteria

The test suite is successful when:
- ✅ All automated tests pass
- ✅ Code coverage >80%
- ✅ All manual tests pass (18/20 minimum)
- ✅ No critical security issues
- ✅ Performance within acceptable limits
- ✅ Documentation is complete and clear

---

**Last Updated:** 2026-01-24
**Test Suite Version:** 1.0
**Status:** ✅ Complete and Ready for Use

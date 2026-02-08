# Manual Testing Guide for Stock Trading System Web UI

## Overview
This guide provides step-by-step instructions for manually testing the web UI implementation for the Stock Trading System.

**Target Components:**
1. dashboard.html - Main web interface
2. app.js - Frontend application logic
3. styles.css - Styling and layout
4. API server integration
5. Static file serving

---

## Prerequisites

### 1. Environment Setup
```bash
# Ensure you're in the project directory
cd /Users/wink/Desktop/my_ai_agent/stock_trading_system

# Install dependencies using UV
uv sync

# Verify installation
uv run python --version
```

### 2. Start the API Server
```bash
# Start the FastAPI server
uv run python -m stock_trading_system.api.server

# Or use uvicorn directly
uv run uvicorn stock_trading_system.api.server:app --reload --host 127.0.0.1 --port 8000
```

**Expected Result:**
- Server starts without errors
- Output shows: `Uvicorn running on http://127.0.0.1:8000`
- API docs available at: `http://127.0.0.1:8000/docs`

---

## Test Case 1: API Server Startup and Health Check

### Steps:
1. Open terminal
2. Start the API server: `uv run python -m stock_trading_system.api.server`
3. Wait for server to start
4. Open browser and navigate to: `http://127.0.0.1:8000/health`

### Expected Results:
- **Status Code:** 200 OK
- **Response Body:**
  ```json
  {
    "status": "ok",
    "service": "stock-trading-system-api",
    "version": "1.0.0"
  }
  ```

### Actual Results:
- Status Code: __________
- Response Body: __________
- Pass/Fail: __________

---

## Test Case 2: Static File Serving - Dashboard HTML

### Steps:
1. Ensure API server is running
2. Open browser and navigate to: `http://127.0.0.1:8000/static/dashboard.html`
   - Alternative paths to try if above doesn't work:
     - `http://127.0.0.1:8000/web/dashboard.html`
     - `http://127.0.0.1:8000/dashboard.html`

### Expected Results:
- **Status Code:** 200 OK
- **Content Type:** `text/html`
- **Page Loads:** Dashboard interface displays correctly
- **Elements Visible:**
  - Header/title bar
  - Stock search or selection interface
  - Data display area (chart or table)
  - Controls/buttons for interaction

### Actual Results:
- Status Code: __________
- Page Loads: Yes/No
- Visible Elements: __________
- Pass/Fail: __________

---

## Test Case 3: Static File Serving - JavaScript

### Steps:
1. Open browser DevTools (F12 or Cmd+Option+I)
2. Go to Network tab
3. Navigate to dashboard.html
4. Check that `app.js` loads successfully

### Expected Results:
- **File Loads:** No 404 errors for app.js
- **Content Type:** `application/javascript` or `text/javascript`
- **No Console Errors:** JavaScript executes without errors
- **Network Request:** Status 200 OK

### Actual Results:
- app.js Loads: Yes/No
- Console Errors: __________
- Pass/Fail: __________

---

## Test Case 4: Static File Serving - CSS Styles

### Steps:
1. Navigate to dashboard.html
2. Open browser DevTools
3. Check the Elements/Inspector tab
4. Verify styles.css is loaded
5. Check that styles are applied to elements

### Expected Results:
- **File Loads:** styles.css loads without 404
- **Content Type:** `text/css`
- **Styles Applied:** Elements have proper styling
- **Visual Appearance:**
  - Professional color scheme
  - Proper spacing and layout
  - Responsive design (works on different screen sizes)

### Actual Results:
- styles.css Loads: Yes/No
- Styles Applied: Yes/No
- Visual Quality: __________
- Pass/Fail: __________

---

## Test Case 5: API Integration - Stock List Endpoint

### Steps:
1. Open browser or use curl
2. Navigate to: `http://127.0.0.1:8000/api/data/stocks?market=a_stock`

### Expected Results:
- **Status Code:** 200 OK
- **Response Format:** JSON array
- **Response Structure:**
  ```json
  [
    {
      "symbol": "000001",
      "name": "平安银行"
    },
    {
      "symbol": "000002",
      "name": "万科A"
    }
  ]
  ```
- **Data:** Returns list of stocks with symbol and name

### Actual Results:
- Status Code: __________
- Response Format: __________
- Data Quality: __________
- Pass/Fail: __________

---

## Test Case 6: API Integration - Daily Data Endpoint

### Steps:
1. Navigate to: `http://127.0.0.1:8000/api/data/daily/000001?market=a_stock`
2. Check response format and data

### Expected Results:
- **Status Code:** 200 OK (if data exists) or 404 (if no data)
- **Response Format:** JSON array of OHLCV data
- **Response Structure:**
  ```json
  [
    {
      "date": "2024-01-01T00:00:00",
      "open": 100.5,
      "high": 102.0,
      "low": 99.5,
      "close": 101.0,
      "volume": 1000000
    }
  ]
  ```
- **Required Fields:** date, open, high, low, close, volume

### Actual Results:
- Status Code: __________
- Response Format: __________
- Required Fields Present: Yes/No
- Pass/Fail: __________

---

## Test Case 7: Web UI - Stock Selection

### Steps:
1. Open dashboard.html in browser
2. Look for stock selection/search interface
3. Try to select or search for a stock
4. Interact with the selection mechanism

### Expected Results:
- **Selection Interface:** Dropdown, search box, or list available
- **Interaction:** Clicking/typing works smoothly
- **Feedback:** Visual feedback when stock is selected
- **API Call:** Frontend makes request to `/api/data/stocks` or similar

### Actual Results:
- Selection Interface Available: Yes/No
- Interaction Works: Yes/No
- API Call Made: Yes/No
- Pass/Fail: __________

---

## Test Case 8: Web UI - Data Display

### Steps:
1. Select a stock from the interface
2. Wait for data to load
3. Check how data is displayed

### Expected Results:
- **Loading Indicator:** Shows loading state while fetching data
- **Data Display:** One or more of:
  - Line chart showing price history
  - Candlestick chart
  - Table with OHLCV data
  - Summary statistics (current price, change, volume)
- **Data Accuracy:** Numbers match API response
- **Date Range:** Shows appropriate time period

### Actual Results:
- Loading Indicator: Yes/No
- Data Display Type: __________
- Data Accuracy: __________
- Pass/Fail: __________

---

## Test Case 9: Web UI - Error Handling

### Steps:
1. Try to fetch data for non-existent stock (e.g., symbol "999999")
2. Disconnect from internet (optional)
3. Check error messages

### Expected Results:
- **Error Message:** User-friendly error displayed
- **No Crashes:** UI remains functional
- **Recovery:** Can try another stock after error
- **Console:** No unhandled exceptions in browser console

### Actual Results:
- Error Message Displayed: Yes/No
- User-Friendly: Yes/No
- UI Remains Functional: Yes/No
- Pass/Fail: __________

---

## Test Case 10: Web UI - Responsive Design

### Steps:
1. Open dashboard.html
2. Resize browser window to different sizes:
   - Desktop (1920x1080)
   - Laptop (1366x768)
   - Tablet (768x1024)
   - Mobile (375x667)
3. Check layout at each size

### Expected Results:
- **Desktop:** Full layout, all features visible
- **Laptop:** Slight adjustments, everything accessible
- **Tablet:** Stacked layout, touch-friendly
- **Mobile:** Single column, large touch targets
- **No Horizontal Scroll:** Content fits viewport width
- **Readable Text:** Text size appropriate for screen size

### Actual Results:
- Desktop: __________
- Laptop: __________
- Tablet: __________
- Mobile: __________
- Pass/Fail: __________

---

## Test Case 11: Web UI - Performance

### Steps:
1. Open browser DevTools Performance tab
2. Start recording
3. Load dashboard.html
4. Select a stock and load data
5. Stop recording
6. Analyze performance metrics

### Expected Results:
- **Initial Load:** < 3 seconds
- **Data Fetch:** < 2 seconds
- **Rendering:** < 1 second
- **Memory:** No significant memory leaks
- **Network:** Minimal requests, proper caching

### Actual Results:
- Initial Load Time: __________
- Data Fetch Time: __________
- Rendering Time: __________
- Pass/Fail: __________

---

## Test Case 12: Web UI - Cross-Browser Compatibility

### Steps:
1. Test dashboard.html in multiple browsers:
   - Chrome/Edge (Chromium)
   - Firefox
   - Safari (if on macOS)
2. Check functionality in each browser

### Expected Results:
- **Chrome/Edge:** Works perfectly
- **Firefox:** Works perfectly
- **Safari:** Works perfectly (with minor visual differences acceptable)
- **All Browsers:** Consistent functionality

### Actual Results:
- Chrome: __________
- Firefox: __________
- Safari: __________
- Pass/Fail: __________

---

## Test Case 13: CORS Configuration

### Steps:
1. Open browser DevTools Console
2. Navigate to dashboard.html
3. Check network requests in Network tab
4. Inspect request/response headers

### Expected Results:
- **CORS Headers:** `Access-Control-Allow-Origin: *` present
- **No CORS Errors:** No errors in browser console
- **Requests Succeed:** All API requests complete successfully

### Actual Results:
- CORS Headers Present: Yes/No
- CORS Errors: __________
- Pass/Fail: __________

---

## Test Case 14: API Documentation

### Steps:
1. Navigate to: `http://127.0.0.1:8000/docs`
2. Explore Swagger UI documentation
3. Try out endpoints from the documentation

### Expected Results:
- **Swagger UI Loads:** Interactive API documentation displays
- **Endpoints Listed:** All API endpoints visible
- **Try It Out:** Can make test requests from documentation
- **Schema Display:** Request/response schemas shown
- **Descriptions:** Each endpoint has description

### Actual Results:
- Swagger UI Loads: Yes/No
- Endpoints Documented: Yes/No
- Interactive Testing Works: Yes/No
- Pass/Fail: __________

---

## Test Case 15: File Organization

### Steps:
1. Check project directory structure
2. Verify web UI files are in correct location
3. Check that static files are properly organized

### Expected Results:
- **File Locations:**
  - dashboard.html in `api/static/` or `web/` directory
  - app.js in same directory as dashboard.html
  - styles.css in same directory as dashboard.html
- **Organization:** Logical grouping of files
- **No Duplicate Files:** No stray copies in multiple locations

### Actual Results:
- Files Found: Yes/No
- Organization: __________
- Pass/Fail: __________

---

## Test Case 16: JavaScript Console - No Errors

### Steps:
1. Open dashboard.html
2. Open browser DevTools Console tab
3. Interact with the UI (select stocks, load data)
4. Monitor console for errors or warnings

### Expected Results:
- **No Red Errors:** Zero JavaScript errors
- **Minimal Warnings:** Few or no warnings
- **Clean Logs:** Only expected log messages
- **API Calls:** Fetch requests visible in network tab

### Actual Results:
- JavaScript Errors: __________
- Warnings: __________
- API Calls Visible: Yes/No
- Pass/Fail: __________

---

## Test Case 17: Data Visualization (if charts implemented)

### Steps:
1. Select a stock with historical data
2. Check if charts render
3. Interact with charts (zoom, hover, etc.)
4. Verify data accuracy in charts

### Expected Results:
- **Chart Renders:** Visual chart displays
- **Accurate Data:** Chart matches API data
- **Interactivity:** Hover tooltips, zoom, pan work
- **Responsiveness:** Chart resizes with window
- **Performance:** Smooth rendering, no lag

### Actual Results:
- Chart Renders: Yes/No
- Interactivity: __________
- Performance: __________
- Pass/Fail: __________

---

## Test Case 18: Input Validation

### Steps:
1. Try entering invalid inputs:
   - Empty stock symbol
   - Special characters in symbol
   - Very long symbol
2. Check form validation

### Expected Results:
- **Validation:** Invalid inputs rejected or handled
- **User Feedback:** Clear error messages
- **No Crashes:** UI remains stable
- **Sanitization:** Inputs sanitized before API calls

### Actual Results:
- Validation Works: Yes/No
- User Feedback: __________
- Pass/Fail: __________

---

## Test Case 19: Loading States

### Steps:
1. Monitor UI when:
   - Page first loads
   - Fetching stock data
   - Switching between stocks

### Expected Results:
- **Loading Indicators:** Spinners, progress bars, or skeleton screens
- **Disabled Controls:** Buttons disabled during loading
- **Clear State:** User knows something is happening
- **State Transitions:** Smooth transitions between loading/error/success

### Actual Results:
- Loading Indicators: Yes/No
- State Management: __________
- Pass/Fail: __________

---

## Test Case 20: Accessibility

### Steps:
1. Test keyboard navigation (Tab, Enter, Esc)
2. Check screen reader compatibility (if available)
3. Verify color contrast
4. Check ARIA labels

### Expected Results:
- **Keyboard Navigation:** Can use UI without mouse
- **Focus Indicators:** Clear focus states
- **Color Contrast:** WCAG AA compliant (4.5:1 for text)
- **ARIA Labels:** Appropriate labels on interactive elements

### Actual Results:
- Keyboard Works: Yes/No
- Focus Visible: Yes/No
- Color Contrast: __________
- Pass/Fail: __________

---

## Summary Checklist

### Files to Verify:
- [ ] pyproject.toml exists and is valid
- [ ] dashboard.html created and functional
- [ ] app.js created and functional
- [ ] styles.css created and functional
- [ ] API server serves static files
- [ ] CORS configured correctly

### Functionality to Verify:
- [ ] Stock list displays
- [ ] Stock selection works
- [ ] Data fetching works
- [ ] Data display works
- [ ] Error handling works
- [ ] Loading states work

### Quality Checks:
- [ ] No console errors
- [ ] Responsive design
- [ ] Cross-browser compatibility
- [ ] Performance acceptable
- [ ] Accessibility considerations

---

## Test Execution Log

**Tester Name:** __________
**Test Date:** __________
**Environment:** __________

### Overall Results:
- Tests Passed: __________ / 20
- Tests Failed: __________ / 20
- Tests Skipped: __________ / 20

### Critical Issues Found:
1. __________
2. __________
3. __________

### Recommendations:
1. __________
2. __________
3. __________

### Sign-off:
- Implementer Review: __________ (Signature) Date: __________
- QA Review: __________ (Signature) Date: __________

---

## Notes for Implementer

### Common Issues to Watch For:
1. **Static file paths:** Ensure FastAPI static mount configuration matches actual file locations
2. **CORS errors:** Verify CORS middleware allows frontend origin
3. **API endpoint changes:** Update frontend if API routes change
4. **Missing data:** Handle cases where stock data doesn't exist
5. **Loading states:** Don't leave users wondering if the app is working

### Performance Tips:
1. Minimize JavaScript bundle size
2. Optimize images and assets
3. Implement caching for API responses
4. Use debouncing for search inputs

### Security Considerations:
1. Sanitize user inputs
2. Don't expose sensitive data in console
3. Use HTTPS in production
4. Validate all API responses

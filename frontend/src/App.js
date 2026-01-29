import React, { useState } from 'react';
import { Play, FileJson, Download, Eye, EyeOff, CheckCircle, XCircle, AlertTriangle, Loader2, Globe, Lock, Code, FileText, Settings, BarChart3, FileSpreadsheet, FileX, History, Monitor, MousePointer, Plus, Trash2, Smartphone, Terminal } from 'lucide-react';

const APITestingTool = () => {
  const [method, setMethod] = useState('GET');
  const [url, setUrl] = useState('');
  const [headers, setHeaders] = useState('{"Content-Type": "application/json"}');
  const [urlError, setUrlError] = useState('');
  const [body, setBody] = useState('{\n  "key": "value"\n}');
  const [testingLevel, setTestingLevel] = useState('Basic');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [responseFormat, setResponseFormat] = useState('JSON');
  const [showTestCases, setShowTestCases] = useState(false);
  const [showPreview, setShowPreview] = useState(false);
  const [testHistory, setTestHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);
  const [expandedHistoryId, setExpandedHistoryId] = useState(null);

  // UI Testing State
  const [activeTab, setActiveTab] = useState('api');
  const [uiUrl, setUiUrl] = useState('http://localhost:5173/');
  const [uiActions, setUiActions] = useState([]);
  const [uiExpectations, setUiExpectations] = useState([]);
  const [uiResults, setUiResults] = useState(null);
  const [uiMode, setUiMode] = useState('ai'); // Always AI mode now
  const [loadingTab, setLoadingTab] = useState(null); // Track which tab is loading


  const validateUrl = (urlToValidate) => {
    if (!urlToValidate) return 'URL is required';
    if (!urlToValidate.startsWith('http://') && !urlToValidate.startsWith('https://')) {
      return 'Please enter a valid URL starting with http:// or https://';
    }
    return '';
  };

  // UI Helper Functions
  const addUiAction = () => {
    setUiActions([...uiActions, { type: 'click', selector: '', value: '', wait_after: 0 }]);
  };

  const removeUiAction = (index) => {
    const newActions = [...uiActions];
    newActions.splice(index, 1);
    setUiActions(newActions);
  };

  const updateUiAction = (index, field, value) => {
    const newActions = [...uiActions];
    newActions[index][field] = value;
    setUiActions(newActions);
  };

  const addUiExpectation = () => {
    setUiExpectations([...uiExpectations, { type: 'text', selector: '', value: '' }]);
  };

  const removeUiExpectation = (index) => {
    const newExp = [...uiExpectations];
    newExp.splice(index, 1);
    setUiExpectations(newExp);
  };

  const updateUiExpectation = (index, field, value) => {
    const newExp = [...uiExpectations];
    newExp[index][field] = value;
    setUiExpectations(newExp);
  };

  const executeUITest = async () => {
    if (!uiUrl) {
      alert('Please enter a target URL');
      return;
    }

    setLoading(true);
    setLoadingTab('ui');
    setUiResults(null);
    setResults(null); // Clear API results if any

    try {
      let endpoint = 'http://localhost:8000/execute-ui-test';
      let payload = {
        url: uiUrl,
        actions: uiActions,
        expectations: uiExpectations,
        name: "UI Automation Test"
      };

      if (uiMode === 'ai') {
        endpoint = 'http://localhost:8000/execute-ai-ui-tests';
        payload = {
          url: uiUrl,
          testing_level: testingLevel
        };
      }

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const data = await response.json();

      if (uiMode === 'ai') {
        // AI returns standard result format
        if (!data.success) {
          throw new Error(data.message || data.detail || 'AI UI Test Failed');
        }
        console.log('UI Test Results:', data);
        console.log('Test Cases:', data.results);
        setResults(data); // Use standarized results view for AI Output
        setShowTestCases(true); // Automatically show test cases for UI tests
      } else {
        // Manual returns simple result object
        if (!response.ok || !data.success) {
          // Show error in UI results instead of just alert
          setUiResults({
            success: false,
            result: {
              status: 'fail',
              test_name: uiTestName || 'UI Test',
              execution_time: 0,
              logs: ['Test execution failed'],
              error_message: data.detail || 'UI Test Failed'
            }
          });
        } else {
          setUiResults(data);
        }
      }

    } catch (error) {
      console.error("UI Test Error:", error);

      // For manual mode, show error in results UI
      if (uiMode === 'manual') {
        setUiResults({
          success: false,
          result: {
            status: 'fail',
            test_name: uiTestName || 'UI Test',
            execution_time: 0,
            logs: ['Exception occurred during test execution'],
            error_message: error.message || 'An unexpected error occurred'
          }
        });
      } else {
        alert(`UI Test Error: ${error.message}`);
      }
    } finally {
      setLoading(false);
      setLoadingTab(null);
      fetchHistory();
    }
  };

  // Load test history from backend on component mount
  const fetchHistory = async () => {
    try {
      const response = await fetch('http://localhost:8000/history');
      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          // Map backend snake_case to frontend camelCase
          const mappedHistory = data.history.map(item => ({
            id: item.id,
            timestamp: item.timestamp,
            endpoint: item.endpoint,
            method: item.method,
            testingLevel: item.testing_level || item.testingLevel,
            summary: item.summary,
            testCases: item.test_cases || item.testCases || []
          }));
          setTestHistory(mappedHistory);
        }
      }
    } catch (error) {
      console.error('Error loading test history:', error);
    }
  };

  // History is fetched only when user clicks "Show History" button

  // Delete history item
  const deleteHistoryItem = async (id, e) => {
    e.stopPropagation();
    if (window.confirm('Delete this history item?')) {
      try {
        await fetch(`http://localhost:8000/history/${id}`, { method: 'DELETE' });
        fetchHistory();
      } catch (error) {
        console.error('Error deleting history item:', error);
      }
    }
  };

  // Load history item into results view
  const loadHistoryItem = (item) => {
    console.log('Loading history item:', item);

    // Check if it's a UI test or API test based on method
    if (item.method === 'UI-TEST') {
      // Load as UI test results
      setActiveTab('ui');
      setUiUrl(item.endpoint);
      setTestingLevel(item.testingLevel || 'Basic');
      setResults({
        success: true,
        results: item.testCases || [],
        summary: item.summary || { total: 0, passed: 0, failed: 0, warnings: 0 },
        endpoint: item.endpoint,
        main_api_status: 200,
        main_response_time: 0,
        main_api_response: {},
        message: `Loaded from history (${item.timestamp})`
      });
    } else {
      // Load as API test results
      setActiveTab('api');
      setUrl(item.endpoint);
      setMethod(item.method);
      setTestingLevel(item.testingLevel || 'Basic');
      setResults({
        success: true,
        results: item.testCases || [],
        summary: item.summary || { total: 0, passed: 0, failed: 0, warnings: 0 },
        endpoint: item.endpoint,
        main_api_status: 200,
        main_response_time: 0,
        main_api_response: item.testCases && item.testCases[0] ? item.testCases[0].response_body : {},
        message: `Loaded from history (${item.timestamp})`
      });
    }
    setShowHistory(false); // Close history panel after loading
    setShowTestCases(true); // Automatically expand test cases when loading from history
  };


  // Format conversion functions
  const formatResponse = (data, format) => {
    switch (format) {
      case 'XML':
        return jsonToXml(data);
      case 'HTML':
        return jsonToHtml(data);
      case 'Plain Text':
        return jsonToPlainText(data);
      case 'JSON':
      default:
        return JSON.stringify(data, null, 2);
    }
  };

  const jsonToXml = (obj, indent = 0) => {
    const spaces = '  '.repeat(indent);
    let xml = '';

    if (typeof obj === 'object' && obj !== null && !Array.isArray(obj)) {
      xml += spaces + '<response>\n';
      for (const [key, value] of Object.entries(obj)) {
        xml += spaces + '  <' + key + '>';
        if (typeof value === 'object') {
          xml += '\n' + jsonToXml(value, indent + 2) + spaces + '  ';
        } else {
          xml += value;
        }
        xml += '</' + key + '>\n';
      }
      xml += spaces + '</response>\n';
    } else if (Array.isArray(obj)) {
      xml += spaces + '<items>\n';
      obj.forEach(item => {
        xml += spaces + '  <item>\n' + jsonToXml(item, indent + 2) + spaces + '  </item>\n';
      });
      xml += spaces + '</items>\n';
    } else {
      xml += obj;
    }

    return xml;
  };

  const jsonToHtml = (obj) => {
    const objToHtml = (o, level = 0) => {
      const indent = '  '.repeat(level);
      let html = '';

      if (typeof o === 'object' && o !== null && !Array.isArray(o)) {
        html += indent + '<div class="object">\n';
        for (const [key, value] of Object.entries(o)) {
          html += indent + '  <div class="property">\n';
          html += indent + '    <span class="key">' + key + ':</span>\n';
          html += indent + '    <span class="value">' + (typeof value === 'object' ? '\n' + objToHtml(value, level + 2) + indent + '    ' : value) + '</span>\n';
          html += indent + '  </div>\n';
        }
        html += indent + '</div>\n';
      } else if (Array.isArray(o)) {
        html += indent + '<div class="array">\n';
        o.forEach(item => {
          html += indent + '  <div class="item">\n' + objToHtml(item, level + 2) + indent + '  </div>\n';
        });
        html += indent + '</div\n';
      } else {
        html += o;
      }

      return html;
    };

    return `<!DOCTYPE html>
<html>
<head>
  <title>API Response</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 20px; }
    .key { font-weight: bold; color: #2c3e50; }
    .value { color: #27ae60; }
    .object, .array { margin-left: 20px; border-left: 2px solid #3498db; padding-left: 10px; }
    .property { margin: 5px 0; }
    .item { margin: 5px 0; padding: 5px; background: #f8f9fa; border-radius: 3px; }
  </style>
</head>
<body>
  <h1>API Response</h1>
  ${objToHtml(obj)}
</body>
</html>`;
  };

  const jsonToPlainText = (obj) => {
    const objToText = (o, indent = 0) => {
      const spaces = '  '.repeat(indent);
      let text = '';

      if (typeof o === 'object' && o !== null && !Array.isArray(o)) {
        for (const [key, value] of Object.entries(o)) {
          text += spaces + key + ': ';
          if (typeof value === 'object') {
            text += '\n' + objToText(value, indent + 2);
          } else {
            text += value;
          }
          text += '\n';
        }
      } else if (Array.isArray(o)) {
        o.forEach((item, index) => {
          text += spaces + '[' + index + ']: ';
          if (typeof item === 'object') {
            text += '\n' + objToText(item, indent + 2);
          } else {
            text += item;
          }
          text += '\n';
        });
      } else {
        text += o;
      }

      return text;
    };

    return objToText(obj);
  };

  // Export functions
  const exportToCSV = () => {
    if (!results) return;

    // Support both API tests (test_cases) and UI tests (results)
    const testCases = results.test_cases || results.results || [];
    if (testCases.length === 0) return;

    const headers = ['Test Name', 'Type', 'Status', 'Expected Status', 'Actual Status', 'Response Time', 'Description'];
    const rows = testCases.map(tc => [
      tc.name || '',
      tc.type || '',
      tc.status || '',
      tc.expected_status || '',
      tc.actual_status || '',
      tc.response_time ? tc.response_time + 'ms' : '',
      tc.message || ''
    ]);

    let csvContent = headers.join(',') + '\n';
    rows.forEach(row => {
      csvContent += row.map(cell => `"${cell}"`).join(',') + '\n';
    });

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'api-test-results-' + Date.now() + '.csv';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const exportToExcel = () => {
    if (!results) return;

    // Support both API tests (test_cases) and UI tests (results)
    const testCases = results.test_cases || results.results || [];
    if (testCases.length === 0) return;

    // Create proper Excel-compatible format using CSV and then convert to Excel-like HTML
    let htmlContent = `<html xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
    <head>
      <meta charset="UTF-8">
      <style>
        body { font-family: Calibri, sans-serif; font-size: 11pt; }
        table { border-collapse: collapse; width: 100%; }
        td { border: 1px solid #000; padding: 8px; font-size: 11pt; }
        th { border: 1px solid #000; padding: 10px; font-weight: bold; background-color: #4472C4; color: white; text-align: left; font-size: 11pt; }
        .section-header { font-size: 14pt; font-weight: bold; background-color: #D9E1F2; padding: 10px; border: 1px solid #000; margin-top: 10px; }
        .info-row { padding: 5px 8px; border: 1px solid #ccc; }
        .summary-table td { padding: 8px; border: 1px solid #000; }
      </style>
    </head>
    <body>
      <table>
        <tr>
          <td colspan="7" class="section-header"><b>API Test Results Report</b></td>
        </tr>
        <tr>
          <td colspan="7" class="info-row"><b>Generated on:</b> ${new Date().toLocaleString()}</td>
        </tr>
      </table>
      
      <br/>
      
      <table>
        <tr>
          <td colspan="7" class="section-header"><b>API Endpoint Information</b></td>
        </tr>
        <tr>
          <td><b>Method:</b></td>
          <td>${results.method}</td>
          <td><b>Status Code:</b></td>
          <td>${results.status_code}</td>
          <td colspan="3"></td>
        </tr>
        <tr>
          <td colspan="2"><b>URL:</b> ${results.endpoint}</td>
          <td><b>Response Time:</b></td>
          <td>${results.response_time}ms</td>
          <td colspan="3"></td>
        </tr>
        <tr>
          <td colspan="7"><b>Message:</b> ${results.message}</td>
        </tr>
      </table>
      
      <br/>
      
      <table>
        <tr>
          <td class="section-header"><b>Total Tests</b></td>
          <td class="section-header"><b>Passed</b></td>
          <td class="section-header"><b>Failed</b></td>
          <td class="section-header"><b>Warnings</b></td>
          <td colspan="3" class="section-header"></td>
        </tr>
        <tr>
          <td style="text-align: center; font-weight: bold; font-size: 14pt;">${results.summary.total}</td>
          <td style="text-align: center; font-weight: bold; font-size: 14pt; color: green;">${results.summary.passed}</td>
          <td style="text-align: center; font-weight: bold; font-size: 14pt; color: red;">${results.summary.failed}</td>
          <td style="text-align: center; font-weight: bold; font-size: 14pt; color: orange;">${results.summary.warnings}</td>
          <td colspan="3"></td>
        </tr>
      </table>
      
      <br/>
      
      <table>
        <tr>
          <th>Test Name</th>
          <th>Type</th>
          <th>Status</th>
          <th>Expected Status</th>
          <th>Actual Status</th>
          <th>Response Time</th>
          <th>Description</th>
        </tr>
        ${testCases.map(tc => `
        <tr>
          <td>${tc.name || ''}</td>
          <td>${tc.type || ''}</td>
          <td style="font-weight: bold; ${tc.status === 'pass' ? 'color: green;' : tc.status === 'fail' ? 'color: red;' : 'color: orange;'}">${tc.status || ''}</td>
          <td style="text-align: center;">${tc.expected_status || ''}</td>
          <td style="text-align: center;">${tc.actual_status || ''}</td>
          <td>${tc.response_time ? tc.response_time + 'ms' : ''}</td>
          <td>${tc.message || ''}</td>
        </tr>
        `).join('')}
      </table>
      
      <br/>
      
      <table>
        <tr>
          <td colspan="7" class="section-header"><b>Response Body</b></td>
        </tr>
        <tr>
          <td colspan="7" style="white-space: pre-wrap; word-wrap: break-word; font-family: Courier New; font-size: 10pt;">
            ${(() => {
        const responseBody = results.response_body || testCases[0]?.response_body?.logs || 'No response body available';
        const formatted = formatResponse(responseBody, 'JSON');
        return (formatted || '').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      })()}
          </td>
        </tr>
      </table>
    </body>
    </html>`;

    const blob = new Blob([htmlContent], { type: 'application/vnd.ms-excel;charset=UTF-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'api-test-results-' + Date.now() + '.xls';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };



  const executeTest = async () => {
    const error = validateUrl(url);
    if (error) {
      setUrlError(error);
      return;
    }
    setUrlError('');

    setLoading(true);
    setLoadingTab('api');

    try {
      // Parse headers and body from text inputs
      let parsedHeaders = {};
      let parsedBody = {};

      try {
        parsedHeaders = JSON.parse(headers);
      } catch (e) {
        console.warn('Invalid headers JSON, using default');
        parsedHeaders = { "Content-Type": "application/json" };
      }

      if (method !== 'GET' && body.trim()) {
        try {
          parsedBody = JSON.parse(body);
        } catch (e) {
          console.warn('Invalid body JSON, using empty object');
          parsedBody = {};
        }
      }

      // Call backend API to generate AND execute test cases in parallel
      console.log('Calling backend for parallel execution...');
      const response = await fetch('http://localhost:8000/execute-test-cases', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          endpoint: url,
          method: method,
          parameters: method !== 'GET' ? parsedBody : {},
          headers: parsedHeaders,
          testing_level: testingLevel,
          max_test_cases: testingLevel === 'Basic' ? 8 : 20
        })
      });

      console.log('Response status:', response.status);

      if (!response.ok) {
        const errorText = await response.text();
        console.error('Backend error response:', errorText);
        throw new Error(`Backend error: ${response.status} - ${errorText}`);
      }

      const data = await response.json();
      console.log('Backend execution data:', data);

      if (!data.success) {
        throw new Error(data.message || 'Failed to execute test cases');
      }

      // Convert backend execution results to frontend format
      const testCases = data.results.map(result => ({
        name: result.name || 'Unnamed Test',
        type: result.type || 'unknown',
        status: result.status || 'unknown',
        status_code: result.response_code || 0,
        response_time: result.response_time || 0,
        message: result.error_message || 'Test case executed',
        expected_status: result.expected_status?.toString() || '200',
        actual_status: result.actual_status?.toString() || '0',
        parameters: result.parameters_used || {},
        headers: result.headers_used || {}
      }));

      const passed = testCases.filter(t => t.status === 'pass').length;
      const failed = testCases.filter(t => t.status === 'fail').length;
      const warnings = testCases.filter(t => t.status === 'warning').length;

      const mockResults = {
        endpoint: url,
        method: method,
        access_type: ' PUBLIC',
        status_code: data.main_api_status !== undefined ? data.main_api_status : 0,
        message: data.main_api_status >= 200 && data.main_api_status < 300 ?
          'Request successful - API is working correctly' :
          `API responded with status ${data.main_api_status}`,
        response_time: data.main_response_time || 0,
        response_body: data.main_api_response || {
          error: 'No response received',
          message: 'Unable to get API response'
        },
        test_cases: testCases,
        summary: {
          total: testCases.length,
          passed: passed,
          failed: failed,
          warnings: warnings
        }
      };

      setResults(mockResults);


      setResults(mockResults);

      // History will be fetched only when user opens history panel
    } catch (error) {
      console.error('Error generating test cases:', error);
      alert(`Error: ${error.message}`);
    } finally {
      setLoading(false);
      setLoadingTab(null);
      fetchHistory();
    }
  };

  const clearHistory = async () => {
    if (window.confirm('Are you sure you want to clear all test history?')) {
      try {
        await fetch('http://localhost:8000/history', { method: 'DELETE' });
        setTestHistory([]);
        setShowHistory(false);
      } catch (error) {
        console.error('Error clearing history:', error);
      }
    }
  };

  const getStatusBadge = (status) => {
    const badges = {
      pass: { color: 'bg-emerald-100 text-emerald-700 border-emerald-200', icon: CheckCircle, text: 'PASS' },
      fail: { color: 'bg-red-100 text-red-700 border-red-200', icon: XCircle, text: 'FAIL' },
      warning: { color: 'bg-amber-100 text-amber-700 border-amber-200', icon: AlertTriangle, text: 'WARNING' }
    };
    const badge = badges[status] || badges.warning;
    const Icon = badge.icon;

    return (
      <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${badge.color}`}>
        <Icon className="w-3.5 h-3.5" />
        {badge.text}
      </span>
    );
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-purple-300 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob"></div>
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-blue-300 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob animation-delay-2000"></div>
        <div className="absolute top-1/2 left-1/2 w-80 h-80 bg-indigo-300 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob animation-delay-4000"></div>
      </div>

      <div className="relative max-w-7xl mx-auto px-4 py-8">
        <div className="text-center mb-12 animate-fade-in">
          <div className="inline-flex items-center justify-center w-20 h-20 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl mb-6 shadow-2xl shadow-indigo-500/50 animate-float">
            <Code className="w-10 h-10 text-white" />
          </div>
          <h1 className="text-5xl font-bold bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 bg-clip-text text-transparent mb-3">
            AI-Powered API Testing Tool
          </h1>
          <p className="text-lg text-gray-600 font-medium">
            Generate, Execute, and Analyze APIs with Intelligent Testing
          </p>
        </div>

        <div className="bg-white/80 backdrop-blur-xl rounded-3xl shadow-2xl border border-white/20 overflow-hidden animate-slide-up">
          {/* Tabs Header */}
          <div className="flex items-center border-b border-gray-200 mb-8">
            <button
              onClick={() => {
                setActiveTab('api');
                setResults(null);
                setUiResults({});
              }}
              className={`flex-1 py-4 text-center font-semibold text-lg transition-all duration-300 relative ${activeTab === 'api'
                ? 'text-indigo-600'
                : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
                }`}
            >
              <div className="flex items-center justify-center gap-2">
                <Globe className="w-5 h-5" />
                REST API Testing
              </div>
              {activeTab === 'api' && (
                <div className="absolute bottom-0 left-0 w-full h-1 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-t-full"></div>
              )}
            </button>
            <button
              onClick={() => {
                setActiveTab('ui');
                setResults(null);
                setUiResults({});
              }}
              className={`flex-1 py-4 text-center font-semibold text-lg transition-all duration-300 relative ${activeTab === 'ui'
                ? 'text-indigo-600'
                : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
                }`}
            >
              <div className="flex items-center justify-center gap-2">
                <Monitor className="w-5 h-5" />
                UI Automation
              </div>
              {activeTab === 'ui' && (
                <div className="absolute bottom-0 left-0 w-full h-1 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-t-full"></div>
              )}
            </button>
          </div>

          {/* API Testing Form */}
          {activeTab === 'api' && (
            <div className="p-8 animate-fade-in">
              <div className="mb-8">
                <div className="flex items-center gap-3 mb-6">
                  <div className="flex items-center justify-center w-10 h-10 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl">
                    <Settings className="w-5 h-5 text-white" />
                  </div>
                  <h2 className="text-2xl font-bold text-gray-800">API Request Configuration</h2>
                </div>

                <div className="grid grid-cols-12 gap-4 mb-6">
                  <div className="col-span-12 md:col-span-2">
                    <label className="block text-sm font-semibold text-gray-700 mb-2">Method</label>
                    <select
                      value={method}
                      onChange={(e) => setMethod(e.target.value)}
                      className="w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all duration-300 font-semibold text-gray-700 bg-white hover:border-indigo-300"
                    >
                      <option>GET</option>
                      <option>POST</option>
                      <option>PUT</option>
                      <option>PATCH</option>
                      <option>DELETE</option>
                    </select>
                  </div>
                  <div className="col-span-12 md:col-span-10">
                    <label htmlFor="endpoint-url" className="block text-sm font-semibold text-gray-700 mb-2">Endpoint URL</label>
                    <input
                      id="endpoint-url"
                      type="text"
                      value={url}
                      onChange={(e) => setUrl(e.target.value)}
                      placeholder="https://api.example.com/endpoint"
                      className={`w-full px-4 py-3 rounded-xl border-2 transition-all duration-300 text-gray-700 placeholder-gray-400 ${urlError
                        ? 'border-red-500 focus:border-red-500 focus:ring-4 focus:ring-red-500/10'
                        : 'border-gray-200 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10'
                        }`}
                    />
                    {urlError && (
                      <p className="mt-2 text-sm text-red-500 font-medium animate-fade-in flex items-center gap-1">
                        <AlertTriangle className="w-4 h-4" />
                        {urlError}
                      </p>
                    )}

                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                  <div>
                    <label className="block text-sm font-semibold text-gray-700 mb-2">Headers (JSON)</label>
                    <textarea
                      value={headers}
                      onChange={(e) => setHeaders(e.target.value)}
                      rows={4}
                      className="w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all duration-300 font-mono text-sm text-gray-700"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-semibold text-gray-700 mb-2">Request Body (JSON)</label>
                    <textarea
                      value={body}
                      onChange={(e) => setBody(e.target.value)}
                      rows={4}
                      className="w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all duration-300 font-mono text-sm text-gray-700"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-1 gap-6 mb-8">
                  <div>
                    <label className="block text-sm font-semibold text-gray-700 mb-2">Testing Level</label>
                    <select
                      value={testingLevel}
                      onChange={(e) => setTestingLevel(e.target.value)}
                      className="w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all duration-300 text-gray-700"
                    >
                      <option>Basic</option>
                      <option>Advanced</option>
                    </select>
                  </div>
                </div>

                <button
                  onClick={executeTest}
                  disabled={loading}
                  className="w-full bg-gradient-to-r from-indigo-600 to-purple-600 text-white px-8 py-4 rounded-xl font-semibold text-lg shadow-lg shadow-indigo-500/50 hover:shadow-xl hover:shadow-indigo-500/60 hover:scale-[1.02] active:scale-[0.98] transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-3"
                >
                  {(loading && loadingTab === 'api') ? (
                    <>
                      <Loader2 className="w-6 h-6 animate-spin" />
                      Testing API...
                    </>
                  ) : (
                    <>
                      <Play className="w-6 h-6" />
                      Run API Tests
                    </>
                  )}
                </button>
              </div>
            </div>
          )}

          {/* UI Automation Form */}
          {activeTab === 'ui' && (
            <div className="p-8 animate-fade-in">
              <div className="mb-8">
                <div className="flex items-center justify-between mb-6">
                  <div className="flex items-center gap-3">
                    <div className="flex items-center justify-center w-10 h-10 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl">
                      <MousePointer className="w-5 h-5 text-white" />
                    </div>
                    <h2 className="text-2xl font-bold text-gray-800">UI Automation Workflow</h2>
                  </div>


                </div>


                <div className="space-y-6">
                  <div className="bg-gradient-to-r from-indigo-50 to-purple-50 p-6 rounded-xl border border-indigo-100">
                    <h3 className="text-lg font-bold text-gray-800 mb-2">Automated Test Generation</h3>
                    <p className="text-gray-600 text-sm mb-4">
                      Enter the URL and our AI will analyze the page, generate test scenarios, and execute them automatically.
                    </p>

                    <div className="grid grid-cols-3 gap-4 mb-4">
                      <div className="col-span-2">
                        <label className="block text-sm font-semibold text-gray-700 mb-2">Target URL</label>
                        <input
                          type="text"
                          value={uiUrl}
                          onChange={(e) => setUiUrl(e.target.value)}
                          placeholder="https://example.com"
                          className="w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all duration-300 text-gray-700 placeholder-gray-400"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-semibold text-gray-700 mb-2">Testing Level</label>
                        <select
                          value={testingLevel}
                          onChange={(e) => setTestingLevel(e.target.value)}
                          className="w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all duration-300 text-gray-700"
                        >
                          <option>Basic</option>
                          <option>Advanced</option>
                        </select>
                      </div>
                    </div>

                    <button
                      onClick={executeUITest}
                      disabled={loading}
                      className="w-full bg-gradient-to-r from-indigo-600 to-purple-600 text-white px-8 py-4 rounded-xl font-semibold text-lg shadow-lg shadow-indigo-500/50 hover:shadow-xl hover:shadow-indigo-500/60 hover:scale-[1.02] active:scale-[0.98] transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-3"
                    >
                      {(loading && loadingTab === 'ui') ? (
                        <>
                          <Loader2 className="w-6 h-6 animate-spin" />
                          Analyzing & Testing...
                        </>
                      ) : (
                        <>
                          <Smartphone className="w-6 h-6" />
                          Generate & Run Tests
                        </>
                      )}
                    </button>
                  </div>
                </div>


              </div>
            </div>
          )}



          {((activeTab === 'api' || (activeTab === 'ui' && uiMode === 'ai')) && results) && (
            <div className="mt-8 space-y-6 animate-fade-in p-8 border-t border-gray-200">
              <div className="h-px bg-gradient-to-r from-transparent via-gray-300 to-transparent"></div>

              <div className="flex items-center gap-3 mb-6">
                <div className="flex items-center justify-center w-10 h-10 bg-gradient-to-br from-emerald-500 to-teal-600 rounded-xl">
                  <BarChart3 className="w-5 h-5 text-white" />
                </div>
                <h2 className="text-2xl font-bold text-gray-800">{activeTab === 'ui' ? 'UI Automation Results' : 'API Test Results'}</h2>
              </div>

              <div className="bg-gradient-to-br from-white to-gray-50 rounded-2xl border-2 border-gray-200 overflow-hidden shadow-lg hover:shadow-xl transition-all duration-300">
                <div className="bg-gradient-to-r from-indigo-600 to-purple-600 px-6 py-4">
                  <div className="grid grid-cols-4 gap-4 text-white font-semibold text-sm">
                    <div>{activeTab === 'ui' ? 'Target Page' : 'Endpoint'}</div>
                    <div>Status</div>
                    <div>Message</div>
                    <div>Actions</div>
                  </div>
                </div>
                <div className="p-6">
                  <div className="grid grid-cols-4 gap-4 items-center">
                    <div>
                      <code className="px-3 py-1.5 bg-gray-100 rounded-lg text-sm font-mono text-gray-700 break-all">
                        {activeTab === 'ui' ? uiUrl : (results.endpoint || url)}
                      </code>
                    </div>
                    <div>
                      {(() => {
                        if (activeTab === 'ui') {
                          // UI Test Status Logic
                          const isSuccess = results.summary && results.summary.failed === 0;
                          return (
                            <span className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold border-2 ${isSuccess
                              ? 'bg-emerald-100 text-emerald-700 border-emerald-200'
                              : 'bg-red-100 text-red-700 border-red-200'
                              }`}>
                              {isSuccess ? <CheckCircle className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
                              {isSuccess ? 'UI Tests Passed' : `${results.summary.failed} Failed`}
                            </span>
                          );
                        } else {
                          // API Test Status Logic
                          const apiStatus = results.status_code || results.main_api_status || 0;
                          const isSuccess = apiStatus >= 200 && apiStatus < 300;
                          const isError = apiStatus >= 400 || apiStatus === 0;

                          if (isSuccess) {
                            return (
                              <span className="inline-flex items-center gap-2 px-4 py-2 bg-emerald-100 text-emerald-700 rounded-full text-sm font-semibold border-2 border-emerald-200">
                                <CheckCircle className="w-4 h-4" />
                                {apiStatus} Success
                              </span>
                            );
                          } else if (isError) {
                            return (
                              <span className="inline-flex items-center gap-2 px-4 py-2 bg-red-100 text-red-700 rounded-full text-sm font-semibold border-2 border-red-200">
                                <XCircle className="w-4 h-4" />
                                {apiStatus} {apiStatus === 0 ? 'Failed' : 'Error'}
                              </span>
                            );
                          } else {
                            return (
                              <span className="inline-flex items-center gap-2 px-4 py-2 bg-amber-100 text-amber-700 rounded-full text-sm font-semibold border-2 border-amber-200">
                                <AlertTriangle className="w-4 h-4" />
                                {apiStatus} Redirect
                              </span>
                            );
                          }
                        }
                      })()}
                    </div>
                    <div className="text-sm text-gray-600">{results.message}</div>
                    <div>
                      <button
                        onClick={() => setShowTestCases(!showTestCases)}
                        className="w-full px-4 py-2 bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-lg font-semibold text-sm hover:shadow-lg hover:scale-105 active:scale-95 transition-all duration-300 flex items-center justify-center gap-2"
                      >
                        {showTestCases ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                        {showTestCases ? 'Hide' : 'View'} Tests
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              {showTestCases && (
                <div className="bg-gradient-to-br from-white to-gray-50 rounded-2xl border-2 border-gray-200 p-6 shadow-lg animate-slide-down">
                  <h3 className="text-xl font-bold text-gray-800 mb-4 flex items-center gap-2">
                    <FileText className="w-5 h-5 text-indigo-600" />
                    Test Cases
                  </h3>

                  <div className="grid grid-cols-4 gap-4 mb-6">
                    <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-4 border border-blue-200">
                      <div className="text-sm font-semibold text-gray-600 mb-1">Total Tests</div>
                      <div className="text-2xl font-bold text-gray-800">{results.summary.total}</div>
                    </div>
                    <div className="bg-gradient-to-br from-emerald-50 to-teal-50 rounded-xl p-4 border border-emerald-200">
                      <div className="text-sm font-semibold text-gray-600 mb-1">Passed</div>
                      <div className="text-2xl font-bold text-emerald-700">{results.summary.passed}</div>
                    </div>
                    <div className="bg-gradient-to-br from-red-50 to-rose-50 rounded-xl p-4 border border-red-200">
                      <div className="text-sm font-semibold text-gray-600 mb-1">Failed</div>
                      <div className="text-2xl font-bold text-red-700">{results.summary.failed}</div>
                    </div>
                    <div className="bg-gradient-to-br from-amber-50 to-yellow-50 rounded-xl p-4 border border-amber-200">
                      <div className="text-sm font-semibold text-gray-600 mb-1">Warnings</div>
                      <div className="text-2xl font-bold text-amber-700">{results.summary.warnings}</div>
                    </div>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead>
                        <tr className="bg-gradient-to-r from-gray-100 to-gray-50 border-b-2 border-gray-200">
                          <th className="px-4 py-3 text-left text-xs font-semibold text-gray-700 uppercase">Test Case Name</th>
                          <th className="px-4 py-3 text-center text-xs font-semibold text-gray-700 uppercase">Duration</th>
                          <th className="px-4 py-3 text-center text-xs font-semibold text-gray-700 uppercase">Result</th>
                          <th className="px-4 py-3 text-left text-xs font-semibold text-gray-700 uppercase">Message</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(results.results || results.test_cases || []).map((test, idx) => (
                          <tr key={idx} className="border-b border-gray-100 hover:bg-gray-50 transition-colors duration-150">
                            <td className="px-4 py-4 text-sm font-medium text-gray-800">{test.name}</td>
                            <td className="px-4 py-4 text-center text-sm font-semibold text-gray-800">
                              {(test.response_time || test.execution_time)
                                ? Math.round(test.response_time || test.execution_time) + 'ms'
                                : '-'}
                            </td>
                            <td className="px-4 py-4 text-center">{getStatusBadge(test.status)}</td>
                            <td className="px-4 py-4 text-sm text-gray-600">{test.error_message || test.message}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}


              {/* Response Body Section - Only for API tests */}
              {activeTab === 'api' && results.response_body && (
                <div className="bg-gradient-to-br from-white to-gray-50 rounded-2xl border-2 border-gray-200 p-6 shadow-lg">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-xl font-bold text-gray-800 flex items-center gap-2">
                      <FileText className="w-5 h-5 text-indigo-600" />
                      Response Body
                    </h3>
                    <select
                      value={responseFormat}
                      onChange={(e) => setResponseFormat(e.target.value)}
                      className="px-4 py-2 rounded-lg border-2 border-gray-200 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all duration-300 text-sm font-semibold text-gray-700"
                    >
                      <option value="JSON">JSON</option>
                      <option value="Plain Text">Plain Text</option>
                      <option value="HTML">HTML</option>
                      <option value="XML">XML</option>
                    </select>
                  </div>
                  <div className="bg-gray-900 rounded-xl p-4 overflow-x-auto">
                    <pre className="text-sm font-mono text-gray-300 whitespace-pre-wrap">
                      {responseFormat === 'JSON' && JSON.stringify(results.response_body, null, 2)}
                      {responseFormat === 'Plain Text' && (() => {
                        const formatPlainText = (obj, indent = 0) => {
                          if (typeof obj === 'string') return obj;
                          if (typeof obj !== 'object' || obj === null) return String(obj);

                          const spaces = '  '.repeat(indent);
                          let result = '';

                          if (Array.isArray(obj)) {
                            obj.forEach((item, index) => {
                              result += `${spaces}[${index}]:\n${formatPlainText(item, indent + 1)}\n`;
                            });
                          } else {
                            Object.entries(obj).forEach(([key, value]) => {
                              if (typeof value === 'object' && value !== null) {
                                result += `${spaces}${key}:\n${formatPlainText(value, indent + 1)}`;
                              } else {
                                result += `${spaces}${key}: ${value}\n`;
                              }
                            });
                          }
                          return result;
                        };
                        return formatPlainText(results.response_body);
                      })()}
                      {responseFormat === 'HTML' && (
                        typeof results.response_body === 'string'
                          ? results.response_body
                          : `<!DOCTYPE html>\n<html>\n<body>\n${JSON.stringify(results.response_body, null, 2)}\n</body>\n</html>`
                      )}
                      {responseFormat === 'XML' && (
                        typeof results.response_body === 'string'
                          ? results.response_body
                          : `<?xml version="1.0" encoding="UTF-8"?>\n<response>\n${Object.entries(results.response_body).map(([key, value]) => `  <${key}>${typeof value === 'object' ? JSON.stringify(value) : value}</${key}>`).join('\n')}\n</response>`
                      )}
                    </pre>
                  </div>
                </div>
              )}

              <div className="bg-gradient-to-br from-white to-gray-50 rounded-2xl border-2 border-gray-200 p-6 shadow-lg">
                <h3 className="text-xl font-bold text-gray-800 mb-4 flex items-center gap-2">
                  <Download className="w-5 h-5 text-indigo-600" />
                  Export Results
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <button
                    onClick={exportToCSV}
                    className="px-6 py-3 bg-gradient-to-r from-emerald-500 to-teal-600 text-white rounded-xl font-semibold hover:shadow-lg hover:scale-105 active:scale-95 transition-all duration-300 flex items-center justify-center gap-2"
                  >
                    <FileSpreadsheet className="w-5 h-5" />
                    CSV
                  </button>
                  <button
                    onClick={exportToExcel}
                    className="px-6 py-3 bg-gradient-to-r from-blue-500 to-indigo-600 text-white rounded-xl font-semibold hover:shadow-lg hover:scale-105 active:scale-95 transition-all duration-300 flex items-center justify-center gap-2"
                  >
                    <FileSpreadsheet className="w-5 h-5" />
                    Excel
                  </button>

                  <button
                    onClick={() => setResults(null)}
                    className="px-6 py-3 bg-gradient-to-r from-gray-500 to-gray-600 text-white rounded-xl font-semibold hover:shadow-lg hover:scale-105 active:scale-95 transition-all duration-300 flex items-center justify-center gap-2"
                  >
                    <Play className="w-5 h-5" />
                    New Test
                  </button>
                </div>
              </div>
            </div>
          )
          }

          {/* Test History Section */}
          {
            true && ( // Always show history section so users can load it
              <div className="mt-8 animate-fade-in">
                <div className="h-px bg-gradient-to-r from-transparent via-gray-300 to-transparent"></div>

                <div className="bg-gradient-to-br from-white to-gray-50 rounded-2xl border-2 border-gray-200 p-6 shadow-lg mt-6">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-xl font-bold text-gray-800 flex items-center gap-2">
                      <History className="w-5 h-5 text-indigo-600" />
                      Test Case History
                      <span className="text-xs font-normal text-gray-500 ml-2">(Saved locally)</span>
                    </h3>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => {
                          if (!showHistory) {
                            fetchHistory(); // Only fetch when opening
                          }
                          setShowHistory(!showHistory);
                        }}
                        className="px-4 py-2 bg-gradient-to-r from-indigo-500 to-purple-600 text-white rounded-lg font-semibold hover:shadow-lg hover:scale-105 active:scale-95 transition-all duration-300 flex items-center gap-2"
                      >
                        {showHistory ? (
                          <>
                            <EyeOff className="w-4 h-4" />
                            Hide History
                          </>
                        ) : (
                          <>
                            <Eye className="w-4 h-4" />
                            Show History
                          </>
                        )}
                      </button>
                      <button
                        onClick={clearHistory}
                        className="px-4 py-2 bg-red-500 hover:bg-red-600 text-white rounded-lg font-semibold text-sm transition-colors flex items-center gap-2"
                      >
                        <FileX className="w-4 h-4" />
                        Clear All History
                      </button>
                    </div>
                  </div>

                  {showHistory && (
                    <div className="space-y-4">
                      {testHistory.length === 0 ? (
                        <div className="text-center py-8 text-gray-500">
                          <p>No test history yet. Run some tests to see history here.</p>
                        </div>
                      ) : (
                        testHistory.map((item) => (
                          <div
                            key={item.id}
                            className="bg-white rounded-xl border-2 border-gray-200 overflow-hidden hover:shadow-md transition-all duration-200"
                          >
                            <div className="p-4">
                              <div className="flex items-center gap-3">
                                {/* Method Badge */}
                                <div className={`px-3 py-1 rounded-lg text-xs font-bold ${item.method === 'GET' ? 'bg-emerald-100 text-emerald-700' :
                                  item.method === 'POST' ? 'bg-blue-100 text-blue-700' :
                                    item.method === 'PUT' ? 'bg-orange-100 text-orange-700' :
                                      item.method === 'PATCH' ? 'bg-purple-100 text-purple-700' :
                                        item.method === 'DELETE' ? 'bg-red-100 text-red-700' :
                                          item.method === 'UI-TEST' ? 'bg-indigo-100 text-indigo-700' :
                                            'bg-gray-100 text-gray-700'
                                  }`}>
                                  {item.method}
                                </div>

                                {/* Endpoint URL */}
                                <div className="flex-1 font-semibold text-gray-800">
                                  {item.endpoint}
                                </div>

                                {/* Test Counts */}
                                {item.summary && (
                                  <div className="flex items-center gap-2">
                                    <div className="flex items-center gap-1 text-emerald-600">
                                      <CheckCircle className="w-4 h-4" />
                                      <span className="text-sm font-bold">{item.summary.passed || 0}</span>
                                    </div>
                                    <div className="flex items-center gap-1 text-red-600">
                                      <XCircle className="w-4 h-4" />
                                      <span className="text-sm font-bold">{item.summary.failed || 0}</span>
                                    </div>
                                    {item.summary.warnings > 0 && (
                                      <div className="flex items-center gap-1 text-amber-600">
                                        <AlertTriangle className="w-4 h-4" />
                                        <span className="text-sm font-bold">{item.summary.warnings}</span>
                                      </div>
                                    )}
                                  </div>
                                )}

                                {/* Timestamp */}
                                <div className="text-xs text-gray-500">
                                  {item.timestamp}
                                </div>

                                {/* Testing Level Badge */}
                                <div className={`px-3 py-1 rounded-lg text-xs font-bold ${item.testingLevel === 'Advanced'
                                  ? 'bg-purple-100 text-purple-700'
                                  : 'bg-blue-100 text-blue-700'
                                  }`}>
                                  {item.testingLevel || 'Basic'}
                                </div>

                                {/* Delete Button */}
                                <button
                                  onClick={(e) => deleteHistoryItem(item.id, e)}
                                  className="p-2 bg-orange-500 hover:bg-orange-600 text-white rounded-lg transition-colors"
                                  title="Delete"
                                >
                                  <FileX className="w-4 h-4" />
                                </button>

                                {/* Expand/Collapse Button */}
                                <button
                                  onClick={() => setExpandedHistoryId(expandedHistoryId === item.id ? null : item.id)}
                                  className={`p-2 text-white rounded-lg transition-colors ${expandedHistoryId === item.id
                                    ? 'bg-indigo-600 hover:bg-indigo-700'
                                    : 'bg-gray-800 hover:bg-gray-900'
                                    }`}
                                  title={expandedHistoryId === item.id ? "Hide Details" : "View Details"}
                                >
                                  {expandedHistoryId === item.id ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                </button>
                              </div>
                            </div>

                            {/* Expanded Test Results */}
                            {expandedHistoryId === item.id && item.testCases && item.testCases.length > 0 && (
                              <div className="border-t-2 border-gray-200 bg-gray-50 p-4">
                                <h4 className="font-bold text-gray-800 mb-3 flex items-center gap-2">
                                  <BarChart3 className="w-4 h-4 text-indigo-600" />
                                  Test Cases Details
                                </h4>
                                <div className="overflow-x-auto">
                                  <table className="w-full">
                                    <thead>
                                      <tr className="bg-gradient-to-r from-gray-200 to-gray-100 border-b-2 border-gray-300">
                                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700 uppercase">Test Name</th>
                                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700 uppercase">Type</th>
                                        <th className="px-3 py-2 text-center text-xs font-semibold text-gray-700 uppercase">Expected</th>
                                        <th className="px-3 py-2 text-center text-xs font-semibold text-gray-700 uppercase">Actual</th>
                                        <th className="px-3 py-2 text-center text-xs font-semibold text-gray-700 uppercase">Result</th>
                                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700 uppercase">Message</th>
                                      </tr>
                                    </thead>
                                    <tbody>
                                      {item.testCases.map((test, idx) => (
                                        <tr key={idx} className="border-b border-gray-200 hover:bg-white transition-colors">
                                          <td className="px-3 py-3 text-sm font-medium text-gray-800">{test.name}</td>
                                          <td className="px-3 py-3 text-xs text-gray-600">
                                            <span className="font-semibold">@{test.type}</span>
                                          </td>
                                          <td className="px-3 py-3 text-center text-sm font-semibold text-gray-800">{test.expected_status || '-'}</td>
                                          <td className="px-3 py-3 text-center text-sm font-semibold text-gray-800">{test.actual_status || '-'}</td>
                                          <td className="px-3 py-3 text-center">{getStatusBadge(test.status)}</td>
                                          <td className="px-3 py-3 text-sm text-gray-600">{test.error_message || test.message}</td>
                                        </tr>
                                      ))}
                                    </tbody>
                                  </table>
                                </div>
                              </div>
                            )}
                          </div>
                        ))
                      )}
                    </div>
                  )}
                </div>
              </div>

            )}

        </div>

        <div className="text-center mt-12 text-gray-600 animate-fade-in">
          <p className="text-sm">© 2026 Acadsigma Internship Project | AI Powered Automated API Testing Tool. All Rights Reserved.</p>
        </div>
      </div>

      <style>{`
        @keyframes blob {
          0%, 100% { transform: translate(0, 0) scale(1); }
          33% { transform: translate(30px, -50px) scale(1.1); }
          66% { transform: translate(-20px, 20px) scale(0.9); }
        }
        @keyframes float {
          0%, 100% { transform: translateY(0px); }
          50% { transform: translateY(-20px); }
        }
        @keyframes fade-in {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        @keyframes slide-up {
          from { opacity: 0; transform: translateY(30px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes slide-down {
          from { opacity: 0; transform: translateY(-20px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .animate-blob { animation: blob 7s infinite; }
        .animation-delay-2000 { animation-delay: 2s; }
        .animation-delay-4000 { animation-delay: 4s; }
        .animate-float { animation: float 3s ease-in-out infinite; }
        .animate-fade-in { animation: fade-in 0.5s ease-out; }
        .animate-slide-up { animation: slide-up 0.6s ease-out; }
        .animate-slide-down { animation: slide-down 0.4s ease-out; }
      `}</style>
    </div >
  );
};

export default APITestingTool;

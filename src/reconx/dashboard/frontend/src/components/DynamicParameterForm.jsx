import React, { useState, useEffect, useMemo, useCallback } from 'react';
import {
  Play,
  RotateCcw,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Eye,
  EyeOff,
  Plus,
  Trash2,
  ChevronDown,
  ChevronRight,
  Shield,
  Sliders,
  HelpCircle,
  Lock,
  Code2,
  Clock,
  Sparkles,
  Layers
} from 'lucide-react';
import {
  validateOperationParameters,
  executeOperation
} from '../api/schemas';
import OperationMonitor from './OperationMonitor';

/**
 * DynamicParameterForm - Schema-Driven Interactive Form for Horizon Capabilities (Stage 366/367)
 *
 * Renders verified parameter controls (text, number, boolean, enum, array, secret, object)
 * backed by authoritative backend validation, execution dispatchers, and live operation monitoring.
 */
export default function DynamicParameterForm({
  schema,
  initialValues = {},
  projectId = null,
  onExecuteSuccess = null,
  onCancel = null,
  readOnly = false,
  showExecutionControls = true,
  onViewResults = null,
  onNavigate = null,
}) {
  // Form values state initialized from schema defaults and passed initialValues
  const [formValues, setFormValues] = useState({});
  const [errors, setErrors] = useState({});
  const [warnings, setWarnings] = useState({});
  const [generalError, setGeneralError] = useState(null);
  const [generalSuccess, setGeneralSuccess] = useState(null);
  const [showSecrets, setShowSecrets] = useState({});
  const [arrayInputs, setArrayInputs] = useState({});
  const [advancedOpen, setAdvancedOpen] = useState(false);
  const [jsonTextValues, setJsonTextValues] = useState({});

  // Lifecycle status: 'IDLE' | 'VALIDATING' | 'RUNNING' | 'COMPLETED' | 'FAILED'
  const [status, setStatus] = useState('IDLE');
  const [executionResult, setExecutionResult] = useState(null);

  // Initialize or reset values from schema
  const initializeDefaults = useCallback(() => {
    if (!schema || !schema.parameters) return;
    const initial = {};
    const initialJsonTexts = {};

    schema.parameters.forEach((param) => {
      if (initialValues[param.name] !== undefined) {
        initial[param.name] = initialValues[param.name];
      } else if (param.default !== undefined && param.default !== null) {
        initial[param.name] = param.default;
      } else {
        // Safe type-specific empty defaults
        switch (param.type) {
          case 'boolean':
            initial[param.name] = undefined;
            break;
          case 'array':
            initial[param.name] = [];
            break;
          case 'object':
            initial[param.name] = {};
            break;
          case 'number':
          case 'integer':
            initial[param.name] = param.constraints?.min_value ?? 0;
            break;
          default:
            initial[param.name] = '';
            break;
        }
      }

      if (param.type === 'object') {
        initialJsonTexts[param.name] = JSON.stringify(initial[param.name] || {}, null, 2);
      }
    });

    setFormValues(initial);
    setJsonTextValues(initialJsonTexts);
    setErrors({});
    setWarnings({});
    setGeneralError(null);
    setGeneralSuccess(null);
    setStatus('IDLE');
  }, [schema, initialValues]);

  useEffect(() => {
    initializeDefaults();
  }, [initializeDefaults]);

  // Group parameters into General vs Advanced
  const { generalParams, advancedParams } = useMemo(() => {
    if (!schema?.parameters) return { generalParams: [], advancedParams: [] };
    const general = [];
    const advanced = [];

    // Sort by order ascending
    const sorted = [...schema.parameters].sort((a, b) => (a.order || 100) - (b.order || 100));

    sorted.forEach((p) => {
      if (p.advanced) {
        advanced.push(p);
      } else {
        general.push(p);
      }
    });

    return { generalParams: general, advancedParams: advanced };
  }, [schema]);

  // Field change handler
  const handleFieldChange = (name, value) => {
    if (readOnly) return;
    setFormValues((prev) => ({
      ...prev,
      [name]: value,
    }));

    // Clear field-specific error when user modifies it
    if (errors[name]) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next[name];
        return next;
      });
    }
  };

  // Toggle secret visibility
  const toggleSecretVisibility = (name) => {
    setShowSecrets((prev) => ({
      ...prev,
      [name]: !prev[name],
    }));
  };

  // Array item addition
  const handleAddArrayItem = (paramName) => {
    const text = (arrayInputs[paramName] || '').trim();
    if (!text) return;

    const currentArray = Array.isArray(formValues[paramName]) ? formValues[paramName] : [];
    if (!currentArray.includes(text)) {
      handleFieldChange(paramName, [...currentArray, text]);
    }
    setArrayInputs((prev) => ({ ...prev, [paramName]: '' }));
  };

  // Array item removal
  const handleRemoveArrayItem = (paramName, index) => {
    const currentArray = Array.isArray(formValues[paramName]) ? formValues[paramName] : [];
    const updated = currentArray.filter((_, idx) => idx !== index);
    handleFieldChange(paramName, updated);
  };

  // Object JSON text change
  const handleJsonObjectChange = (paramName, text) => {
    setJsonTextValues((prev) => ({ ...prev, [paramName]: text }));
    try {
      const parsed = JSON.parse(text);
      handleFieldChange(paramName, parsed);
      setErrors((prev) => {
        const next = { ...prev };
        delete next[paramName];
        return next;
      });
    } catch (e) {
      setErrors((prev) => ({
        ...prev,
        [paramName]: `Invalid JSON syntax: ${e.message}`,
      }));
    }
  };

  // Client & Server Validation
  const validateForm = async () => {
    if (!schema) return false;
    setStatus('VALIDATING');
    setGeneralError(null);
    setGeneralSuccess(null);

    try {
      const payload = Object.fromEntries(
        Object.entries(formValues).filter(([, v]) => v !== undefined)
      );
      const result = await validateOperationParameters(
        schema.capability_id,
        schema.operation_id,
        payload
      );

      const fieldErrors = {};
      const fieldWarnings = {};

      if (result.errors && result.errors.length > 0) {
        result.errors.forEach((err) => {
          fieldErrors[err.field] = err.message;
        });
      }

      if (result.warnings && result.warnings.length > 0) {
        result.warnings.forEach((warn) => {
          fieldWarnings[warn.field] = warn.message;
        });
      }

      setErrors(fieldErrors);
      setWarnings(fieldWarnings);

      if (result.is_valid) {
        setGeneralSuccess('Parameters validated successfully according to schema specifications.');
        setStatus('IDLE');
        return true;
      } else {
        setGeneralError('Validation failed. Please review the highlighted fields below.');
        setStatus('FAILED');
        return false;
      }
    } catch (err) {
      console.error('Validation request failed:', err);
      setGeneralError(err.message || 'Error communicating with schema validation engine');
      setStatus('FAILED');
      return false;
    }
  };

  // Execution dispatch
  const handleExecute = async (e) => {
    if (e) e.preventDefault();
    if (!schema || readOnly) return;

    // Prevent double submission
    if (status === 'RUNNING' || status === 'VALIDATING') return;

    // First validate
    const isValid = await validateForm();
    if (!isValid) return;

    setStatus('RUNNING');
    setGeneralError(null);
    setGeneralSuccess(null);
    setExecutionResult(null);

    try {
      const payload = Object.fromEntries(
        Object.entries(formValues).filter(([, v]) => v !== undefined)
      );
      const response = await executeOperation(
        schema.capability_id,
        schema.operation_id,
        payload,
        projectId
      );

      setExecutionResult(response);

      if (response.status === 'COMPLETED' || response.status === 'QUEUED') {
        setStatus('COMPLETED');
        setGeneralSuccess(
          `Operation dispatched successfully. Execution ID: ${response.execution_id} (${response.execution_time_ms.toFixed(1)}ms)`
        );
        if (onExecuteSuccess) {
          onExecuteSuccess(response);
        }
      } else {
        setStatus('FAILED');
        setGeneralError(
          response.errors?.join('; ') || `Operation finished with status: ${response.status}`
        );
      }
    } catch (err) {
      console.error('Execution dispatch error:', err);
      setStatus('FAILED');
      setGeneralError(err.message || 'Execution dispatcher failed unexpectedly');
    }
  };

  if (!schema) {
    return (
      <div className="p-4 bg-gray-950 border border-gray-800 rounded-lg text-sm text-gray-400">
        No schema descriptor provided for parameter rendering.
      </div>
    );
  }

  // Render individual input control based on parameter type
  const renderParameterControl = (param) => {
    const value = formValues[param.name];
    const hasError = !!errors[param.name];
    const hasWarning = !!warnings[param.name];
    const errorMsg = errors[param.name];
    const warningMsg = warnings[param.name];
    const isSecretVisible = !!showSecrets[param.name];

    return (
      <div key={param.name} className="space-y-1.5 py-1">
        <div className="flex items-center justify-between">
          <label
            htmlFor={`param-${param.name}`}
            className="text-xs font-semibold text-gray-200 flex items-center gap-1.5"
          >
            <span>{param.label || param.name}</span>
            {param.required && <span className="text-red-400 font-mono text-xs">*</span>}
            {param.sensitive && (
              <span className="text-[10px] bg-red-950 text-red-400 border border-red-900 px-1 py-0.2 rounded flex items-center gap-1">
                <Lock size={10} /> Secret
              </span>
            )}
            <span className="text-[10px] text-gray-500 font-mono">({param.type})</span>
          </label>

          {param.compatibility && (
            <span className="text-[10px] text-purple-400 font-mono bg-purple-950/60 border border-purple-900/60 px-1.5 rounded">
              {param.compatibility}
            </span>
          )}
        </div>

        {param.description && (
          <p className="text-[11px] text-gray-400 leading-snug">{param.description}</p>
        )}

        {/* Control element selection */}
        <div className="relative mt-1">
          {/* TRI-STATE BOOLEAN CONTROL (Default / Enabled / Disabled) */}
          {param.type === 'boolean' ? (
            <div
              id={`param-${param.name}`}
              role="group"
              aria-label={param.label}
              data-state={value === true ? 'true' : value === false ? 'false' : 'unset'}
              className="inline-flex items-center gap-1 rounded-md border border-gray-800 bg-gray-950 p-0.5 mt-1"
            >
              {[
                { label: 'Default', val: undefined, activeCls: 'bg-gray-700 text-gray-100' },
                { label: 'Enabled', val: true, activeCls: 'bg-cyan-600 text-white' },
                { label: 'Disabled', val: false, activeCls: 'bg-rose-700 text-white' },
              ].map((opt) => {
                const isSelected = value === opt.val;
                return (
                  <button
                    key={opt.label}
                    type="button"
                    disabled={readOnly}
                    aria-pressed={isSelected}
                    onClick={() => handleFieldChange(param.name, opt.val)}
                    className={`px-2.5 py-1 text-xs font-medium rounded transition-colors ${
                      isSelected ? opt.activeCls : 'text-gray-400 hover:text-gray-200'
                    } ${readOnly ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>
          ) : param.type === 'enum' ? (
            /* ENUM SELECT */
            <select
              id={`param-${param.name}`}
              value={value ?? ''}
              disabled={readOnly}
              onChange={(e) => handleFieldChange(param.name, e.target.value)}
              className={`w-full bg-gray-950 border text-xs text-gray-200 rounded px-3 py-2 focus:outline-none focus:ring-1 focus:ring-cyan-500 ${
                hasError ? 'border-red-600' : 'border-gray-800'
              } ${readOnly ? 'opacity-50 cursor-not-allowed' : ''}`}
            >
              {param.enum_values?.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          ) : param.type === 'number' || param.type === 'integer' ? (
            /* NUMBER INPUT */
            <input
              type="number"
              id={`param-${param.name}`}
              value={value ?? ''}
              min={param.constraints?.min_value}
              max={param.constraints?.max_value}
              step={param.constraints?.step || (param.type === 'integer' ? '1' : 'any')}
              disabled={readOnly}
              placeholder={param.placeholder || ''}
              onChange={(e) => {
                const val = e.target.value;
                if (val === '') {
                  handleFieldChange(param.name, null);
                } else {
                  handleFieldChange(
                    param.name,
                    param.type === 'integer' ? parseInt(val, 10) : parseFloat(val)
                  );
                }
              }}
              className={`w-full bg-gray-950 border text-xs text-gray-200 rounded px-3 py-2 focus:outline-none focus:ring-1 focus:ring-cyan-500 font-mono ${
                hasError ? 'border-red-600' : 'border-gray-800'
              } ${readOnly ? 'opacity-50 cursor-not-allowed' : ''}`}
            />
          ) : param.type === 'secret' ? (
            /* SECRET PASSWORD INPUT */
            <div className="relative">
              <input
                type={isSecretVisible ? 'text' : 'password'}
                id={`param-${param.name}`}
                value={value ?? ''}
                disabled={readOnly}
                placeholder={param.placeholder || 'Enter sensitive secret...'}
                onChange={(e) => handleFieldChange(param.name, e.target.value)}
                className={`w-full bg-gray-950 border text-xs text-gray-200 rounded px-3 py-2 pr-10 focus:outline-none focus:ring-1 focus:ring-cyan-500 font-mono ${
                  hasError ? 'border-red-600' : 'border-gray-800'
                } ${readOnly ? 'opacity-50 cursor-not-allowed' : ''}`}
              />
              <button
                type="button"
                onClick={() => toggleSecretVisibility(param.name)}
                className="absolute right-2 top-2 text-gray-400 hover:text-gray-200 focus:outline-none"
                title={isSecretVisible ? 'Mask secret' : 'Reveal secret'}
              >
                {isSecretVisible ? <EyeOff size={14} /> : <Eye size={14} />}
              </button>
            </div>
          ) : param.type === 'array' ? (
            /* ARRAY TAG/CHIP LIST */
            <div className="space-y-2">
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder={param.placeholder || 'Add item and press Enter...'}
                  value={arrayInputs[param.name] || ''}
                  disabled={readOnly}
                  onChange={(e) =>
                    setArrayInputs((prev) => ({ ...prev, [param.name]: e.target.value }))
                  }
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      handleAddArrayItem(param.name);
                    }
                  }}
                  className="flex-1 bg-gray-950 border border-gray-800 text-xs text-gray-200 rounded px-3 py-1.5 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                />
                <button
                  type="button"
                  disabled={readOnly || !(arrayInputs[param.name] || '').trim()}
                  onClick={() => handleAddArrayItem(param.name)}
                  className="px-2.5 py-1.5 bg-gray-800 hover:bg-gray-700 disabled:opacity-40 text-xs text-cyan-400 rounded flex items-center gap-1 font-medium"
                >
                  <Plus size={13} /> Add
                </button>
              </div>

              {/* Items chips */}
              <div className="flex flex-wrap gap-1.5 min-h-[28px] p-1.5 bg-gray-950/70 border border-gray-900 rounded">
                {Array.isArray(value) && value.length > 0 ? (
                  value.map((item, idx) => (
                    <span
                      key={idx}
                      className="bg-gray-900 border border-gray-800 text-cyan-300 text-xs px-2 py-0.5 rounded flex items-center gap-1.5 font-mono"
                    >
                      <span>{String(item)}</span>
                      {!readOnly && (
                        <button
                          type="button"
                          onClick={() => handleRemoveArrayItem(param.name, idx)}
                          className="text-gray-500 hover:text-red-400"
                        >
                          <Trash2 size={11} />
                        </button>
                      )}
                    </span>
                  ))
                ) : (
                  <span className="text-[11px] text-gray-600 italic px-1">No items configured</span>
                )}
              </div>
            </div>
          ) : param.type === 'object' ? (
            /* OBJECT JSON TEXTAREA */
            <div className="space-y-1">
              <textarea
                id={`param-${param.name}`}
                rows={4}
                value={jsonTextValues[param.name] ?? ''}
                disabled={readOnly}
                placeholder={param.placeholder || '{\n  "key": "value"\n}'}
                onChange={(e) => handleJsonObjectChange(param.name, e.target.value)}
                className={`w-full bg-gray-950 border text-xs text-cyan-300 font-mono rounded px-3 py-2 focus:outline-none focus:ring-1 focus:ring-cyan-500 ${
                  hasError ? 'border-red-600' : 'border-gray-800'
                } ${readOnly ? 'opacity-50 cursor-not-allowed' : ''}`}
              />
            </div>
          ) : (
            /* STANDARD STRING INPUT */
            <input
              type="text"
              id={`param-${param.name}`}
              value={value ?? ''}
              disabled={readOnly}
              placeholder={param.placeholder || ''}
              maxLength={param.constraints?.max_length}
              onChange={(e) => handleFieldChange(param.name, e.target.value)}
              className={`w-full bg-gray-950 border text-xs text-gray-200 rounded px-3 py-2 focus:outline-none focus:ring-1 focus:ring-cyan-500 ${
                hasError ? 'border-red-600' : 'border-gray-800'
              } ${readOnly ? 'opacity-50 cursor-not-allowed' : ''}`}
            />
          )}
        </div>

        {/* Help text or constraints */}
        {param.help_text && (
          <p className="text-[10px] text-gray-500 flex items-center gap-1 mt-0.5">
            <HelpCircle size={10} className="text-gray-500" />
            <span>{param.help_text}</span>
          </p>
        )}

        {/* Error message */}
        {hasError && (
          <div className="flex items-center gap-1.5 text-xs text-red-400 mt-1">
            <XCircle size={13} className="shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Warning message */}
        {hasWarning && !hasError && (
          <div className="flex items-center gap-1.5 text-xs text-amber-400 mt-1">
            <AlertTriangle size={13} className="shrink-0" />
            <span>{warningMsg}</span>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-5 bg-gray-900 border border-gray-800 rounded-lg p-5">
      {/* Header and Safety Boundary */}
      <div className="border-b border-gray-800 pb-3 flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-bold text-gray-100">{schema.title}</h3>
            <span
              className={`text-[10px] font-bold px-2 py-0.5 rounded border uppercase ${
                schema.safety_boundary === 'READ_ONLY'
                  ? 'bg-blue-950 text-blue-300 border-blue-800'
                  : schema.safety_boundary === 'OFFLINE_ONLY'
                  ? 'bg-emerald-950 text-emerald-300 border-emerald-800'
                  : schema.safety_boundary === 'MUTATION_GATED'
                  ? 'bg-purple-950 text-purple-300 border-purple-800'
                  : 'bg-amber-950 text-amber-300 border-amber-800'
              }`}
            >
              {schema.safety_boundary}
            </span>
          </div>
          <p className="text-xs text-gray-400 mt-1 leading-relaxed">{schema.description}</p>
        </div>

        {schema.api_endpoint && (
          <div className="text-[11px] font-mono text-cyan-400 bg-cyan-950/70 border border-cyan-800/80 px-2 py-0.5 rounded">
            {schema.http_method} {schema.api_endpoint}
          </div>
        )}
      </div>

      {/* Global Alerts */}
      {generalError && (
        <div className="bg-red-950/70 border border-red-800 text-red-200 px-3 py-2 rounded text-xs flex items-center gap-2">
          <XCircle size={16} className="text-red-400 shrink-0" />
          <span>{generalError}</span>
        </div>
      )}

      {generalSuccess && (
        <div className="bg-emerald-950/70 border border-emerald-800 text-emerald-200 px-3 py-2 rounded text-xs flex items-center gap-2">
          <CheckCircle2 size={16} className="text-emerald-400 shrink-0" />
          <span>{generalSuccess}</span>
        </div>
      )}

      {/* Form Body */}
      <form onSubmit={handleExecute} className="space-y-4">
        {/* General Parameters */}
        <div className="space-y-3">
          {generalParams.map((p) => renderParameterControl(p))}
        </div>

        {/* Collapsible Advanced Parameters */}
        {advancedParams.length > 0 && (
          <div className="pt-2 border-t border-gray-800">
            <button
              type="button"
              onClick={() => setAdvancedOpen(!advancedOpen)}
              className="w-full flex items-center justify-between text-xs font-semibold text-gray-400 hover:text-gray-200 py-1.5 focus:outline-none"
            >
              <div className="flex items-center gap-1.5">
                <Sliders size={13} className="text-cyan-400" />
                <span>Advanced Configuration Options ({advancedParams.length})</span>
              </div>
              {advancedOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            </button>

            {advancedOpen && (
              <div className="mt-3 pl-3 border-l-2 border-gray-800 space-y-3">
                {advancedParams.map((p) => renderParameterControl(p))}
              </div>
            )}
          </div>
        )}

        {/* Execution Output & Live Monitoring Panel (Stage 367) */}
        {executionResult && (
          <div className="mt-4 space-y-3">
            {executionResult.execution_id && (
              <OperationMonitor
                operationId={executionResult.execution_id}
                onViewResults={(opId) => {
                  if (onViewResults) {
                    onViewResults(opId);
                  } else if (onNavigate) {
                    onNavigate('results', { operationId: opId });
                  }
                }}
              />
            )}
            <div className="p-3 bg-gray-950 border border-gray-800 rounded text-xs space-y-2">
              <div className="flex items-center justify-between text-gray-400 border-b border-gray-800 pb-1.5">
                <span className="font-semibold text-gray-300">Execution Output</span>
                <span className="font-mono text-[10px] text-cyan-400">
                  ID: {executionResult.execution_id}
                </span>
              </div>
              <pre className="text-[11px] font-mono text-gray-300 max-h-48 overflow-y-auto bg-gray-900/60 p-2 rounded">
                {JSON.stringify(executionResult.result, null, 2)}
              </pre>
            </div>
          </div>
        )}

        {/* Action Controls */}
        <div className="pt-4 border-t border-gray-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={initializeDefaults}
              disabled={readOnly || status === 'RUNNING' || status === 'VALIDATING'}
              className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 disabled:opacity-40 text-gray-300 text-xs font-medium rounded flex items-center gap-1.5 transition"
            >
              <RotateCcw size={13} />
              <span>Reset Defaults</span>
            </button>

            <button
              type="button"
              onClick={validateForm}
              disabled={status === 'RUNNING' || status === 'VALIDATING'}
              className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 disabled:opacity-40 text-cyan-400 text-xs font-medium rounded flex items-center gap-1.5 transition"
            >
              <CheckCircle2 size={13} />
              <span>{status === 'VALIDATING' ? 'Validating...' : 'Validate Schema'}</span>
            </button>
          </div>

          <div className="flex items-center gap-2">
            {onCancel && (
              <button
                type="button"
                onClick={onCancel}
                className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 text-xs font-medium rounded transition"
              >
                Cancel
              </button>
            )}

            {showExecutionControls && !readOnly && (
              <button
                type="submit"
                disabled={status === 'RUNNING' || status === 'VALIDATING'}
                className="px-4 py-1.5 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-xs font-semibold rounded flex items-center gap-1.5 shadow transition"
              >
                {status === 'RUNNING' ? (
                  <>
                    <Clock size={14} className="animate-spin" />
                    <span>Executing...</span>
                  </>
                ) : (
                  <>
                    <Play size={14} fill="currentColor" />
                    <span>Run Operation</span>
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      </form>
    </div>
  );
}

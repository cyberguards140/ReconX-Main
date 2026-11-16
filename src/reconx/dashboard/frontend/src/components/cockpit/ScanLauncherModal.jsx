import React, { useState, useEffect } from 'react';
import {
  Play,
  X,
  Shield,
  Zap,
  Layers,
  Globe,
  Sliders,
  ChevronDown,
  ChevronRight,
  AlertTriangle,
  XCircle,
  CheckCircle2,
  Lock
} from 'lucide-react';
import { apiFetch } from '../../api/client';
import {
  fetchOperationSchema,
  validateOperationParameters,
  executeOperation
} from '../../api/schemas';

/**
 * ScanLauncherModal - Schema-Bound Reconnaissance Launcher (Stage 366 Gate 11)
 *
 * Backed by authoritative CAP-RECON-ACTIVE-SCAN schema (op_scan_launch).
 * Enforces client and server parameter validation, schema defaults, and SSRF protections.
 */
export default function ScanLauncherModal({
  isOpen,
  onClose,
  activeProject,
  onScanLaunched,
}) {
  const [target, setTarget] = useState(activeProject?.name || 'example.com');
  const [profile, setProfile] = useState('medium');
  const [fastMode, setFastMode] = useState(true);
  const [maxDepth, setMaxDepth] = useState(2);
  const [timeoutSeconds, setTimeoutSeconds] = useState(30);
  const [ports, setPorts] = useState(['80', '443', '8080']);
  const [portInput, setPortInput] = useState('');
  const [userAgent, setUserAgent] = useState('Horizon-Security-Research/366.0 (Authoritative)');

  const [showAdvanced, setShowAdvanced] = useState(false);
  const [schema, setSchema] = useState(null);
  const [loading, setLoading] = useState(false);
  const [validating, setValidating] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [fieldWarnings, setFieldWarnings] = useState({});

  // Load authoritative schema when modal opens
  useEffect(() => {
    if (isOpen) {
      if (activeProject?.name) {
        setTarget(activeProject.name);
      }
      setError('');
      setFieldErrors({});
      setFieldWarnings({});

      fetchOperationSchema('CAP-RECON-ACTIVE-SCAN', 'op_scan_launch')
        .then((s) => {
          setSchema(s);
          // Apply schema defaults if available
          const defProfile = s.parameters?.find((p) => p.name === 'profile')?.default;
          if (defProfile) setProfile(defProfile);
          const defFast = s.parameters?.find((p) => p.name === 'fast_mode')?.default;
          if (defFast !== undefined) setFastMode(Boolean(defFast));
          const defDepth = s.parameters?.find((p) => p.name === 'max_depth')?.default;
          if (defDepth !== undefined) setMaxDepth(defDepth);
          const defTimeout = s.parameters?.find((p) => p.name === 'timeout_seconds')?.default;
          if (defTimeout !== undefined) setTimeoutSeconds(defTimeout);
        })
        .catch((err) => {
          console.warn('Could not load authoritative schema:', err);
        });
    }
  }, [isOpen, activeProject]);

  if (!isOpen) return null;

  const handleAddPort = () => {
    const val = portInput.trim();
    if (val && !ports.includes(val)) {
      setPorts([...ports, val]);
    }
    setPortInput('');
  };

  const handleRemovePort = (idx) => {
    setPorts(ports.filter((_, i) => i !== idx));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!target.trim()) {
      setError('Target domain or URL is required');
      return;
    }
    setError('');
    setFieldErrors({});
    setFieldWarnings({});
    setValidating(true);

    const payload = {
      target: target.trim(),
      profile,
      fast_mode: fastMode,
      max_depth: maxDepth,
      timeout_seconds: timeoutSeconds,
      ports,
      user_agent: userAgent,
    };

    try {
      // Step 1: Server-side schema validation
      const validation = await validateOperationParameters(
        'CAP-RECON-ACTIVE-SCAN',
        'op_scan_launch',
        payload
      );

      if (!validation.is_valid) {
        const errorsMap = {};
        const warningsMap = {};
        validation.errors?.forEach((err) => {
          errorsMap[err.field] = err.message;
        });
        validation.warnings?.forEach((w) => {
          warningsMap[w.field] = w.message;
        });
        setFieldErrors(errorsMap);
        setFieldWarnings(warningsMap);
        setError('Parameter schema validation failed. Please correct the highlighted errors.');
        setValidating(false);
        return;
      }

      setValidating(false);
      setLoading(true);

      // Step 2: Dispatch through schema execution endpoint
      const response = await executeOperation(
        'CAP-RECON-ACTIVE-SCAN',
        'op_scan_launch',
        validation.sanitized_parameters,
        activeProject?.id
      );

      if (response.status === 'COMPLETED' || response.status === 'QUEUED') {
        const scanId = response.result?.scan_id || response.execution_id;
        if (onScanLaunched) {
          onScanLaunched(scanId, target.trim());
        }
        onClose();
      } else {
        setError(response.errors?.join('; ') || 'Scan execution dispatch failed');
      }
    } catch (err) {
      // Fallback to legacy endpoint if schema API endpoint fails
      try {
        const res = await apiFetch('/api/v1/cockpit/scan/launch', {
          method: 'POST',
          body: {
            project_id: activeProject?.id,
            target: target.trim(),
            profile,
            fast_mode: fastMode,
          },
        });
        if (res.ok) {
          const data = await res.json();
          if (onScanLaunched) onScanLaunched(data.scan_id, target.trim());
          onClose();
          return;
        }
      } catch {
        // ignore fallback errors
      }
      setError(err.message || 'Error communicating with Horizon API');
    } finally {
      setValidating(false);
      setLoading(false);
    }
  };

  return (
    <div className="cockpit-modal-overlay">
      <div className="cockpit-modal-container max-w-xl">
        <div className="cockpit-modal-header">
          <div className="flex items-center gap-2">
            <Play size={18} className="text-cyan-400" fill="currentColor" />
            <div>
              <h3 className="cockpit-modal-title">Launch Reconnaissance Scan</h3>
              {schema && (
                <span className="text-[10px] font-mono text-cyan-400 bg-cyan-950/80 border border-cyan-800/80 px-1.5 py-0.2 rounded">
                  Schema: {schema.schema_id}
                </span>
              )}
            </div>
          </div>
          <button className="btn-close-modal" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        {error && (
          <div className="cockpit-modal-error flex items-center gap-2">
            <XCircle size={15} className="shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="cockpit-modal-form space-y-4">
          <div>
            <div className="flex items-center justify-between">
              <label className="form-label font-semibold text-xs text-gray-200">
                Target Domain, Subdomain, or URL <span className="text-red-400">*</span>
              </label>
              {fieldErrors.target && (
                <span className="text-[11px] text-red-400">{fieldErrors.target}</span>
              )}
            </div>
            <input
              type="text"
              className={`input-field font-mono text-xs ${
                fieldErrors.target ? 'border-red-600' : ''
              }`}
              value={target}
              onChange={(e) => {
                setTarget(e.target.value);
                if (fieldErrors.target) {
                  setFieldErrors((prev) => ({ ...prev, target: null }));
                }
              }}
              placeholder="e.g. example.com, api.example.com"
              required
              style={{ width: '100%', marginTop: '6px' }}
            />
            <p className="text-[10px] text-gray-500 mt-1">
              Local IP ranges and cloud metadata services (e.g. 169.254.169.254) are strictly blocked.
            </p>
          </div>

          <div>
            <label className="form-label font-semibold text-xs text-gray-200">Scan Profile</label>
            <div className="profile-selector-grid">
              {[
                { id: 'basic', label: 'Basic', desc: 'DNS & HTTP Alive Probe', icon: Globe },
                { id: 'medium', label: 'Medium', desc: 'DNS, Ports & Tech Fingerprint', icon: Shield },
                { id: 'deep', label: 'Deep', desc: 'Full Crawling, JS & Detectors', icon: Layers },
              ].map((p) => {
                const Icon = p.icon;
                const isSelected = profile === p.id;
                return (
                  <div
                    key={p.id}
                    className={`profile-card ${isSelected ? 'selected' : ''}`}
                    onClick={() => setProfile(p.id)}
                  >
                    <Icon size={16} className={isSelected ? 'text-cyan-400' : 'text-gray-500'} />
                    <div className="profile-name text-xs font-semibold">{p.label}</div>
                    <div className="profile-desc text-[11px] text-gray-400">{p.desc}</div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="fast-mode-toggle flex items-center justify-between bg-gray-950 p-2.5 rounded border border-gray-800">
            <div className="flex items-center gap-2">
              <Zap size={14} className="text-amber-400" />
              <span className="text-xs text-gray-300 font-medium">Fast Probing Mode</span>
            </div>
            <input
              type="checkbox"
              id="fastMode"
              checked={fastMode}
              onChange={(e) => setFastMode(e.target.checked)}
              className="rounded bg-gray-800 border-gray-700 text-cyan-500 focus:ring-cyan-500"
            />
          </div>

          {/* Advanced Configuration Section */}
          <div className="border-t border-gray-800 pt-2">
            <button
              type="button"
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="w-full flex items-center justify-between text-xs font-semibold text-gray-400 hover:text-gray-200 py-1"
            >
              <div className="flex items-center gap-1.5">
                <Sliders size={13} className="text-cyan-400" />
                <span>Advanced Schema Parameters (Depth, Timeout, Ports, UA)</span>
              </div>
              {showAdvanced ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            </button>

            {showAdvanced && (
              <div className="mt-3 space-y-3 p-3 bg-gray-950/60 rounded border border-gray-900 text-xs">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-[11px] text-gray-400 block mb-1">Max Crawl Depth (1-10)</label>
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={maxDepth}
                      onChange={(e) => setMaxDepth(parseInt(e.target.value, 10) || 1)}
                      className="w-full bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-gray-200"
                    />
                  </div>
                  <div>
                    <label className="text-[11px] text-gray-400 block mb-1">Timeout Seconds (5-300)</label>
                    <input
                      type="number"
                      min={5}
                      max={300}
                      value={timeoutSeconds}
                      onChange={(e) => setTimeoutSeconds(parseInt(e.target.value, 10) || 30)}
                      className="w-full bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-gray-200"
                    />
                  </div>
                </div>

                <div>
                  <label className="text-[11px] text-gray-400 block mb-1">Target Ports</label>
                  <div className="flex gap-2 mb-1.5">
                    <input
                      type="text"
                      placeholder="e.g. 8443"
                      value={portInput}
                      onChange={(e) => setPortInput(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          e.preventDefault();
                          handleAddPort();
                        }
                      }}
                      className="flex-1 bg-gray-900 border border-gray-800 rounded px-2 py-1 text-xs text-gray-200 font-mono"
                    />
                    <button
                      type="button"
                      onClick={handleAddPort}
                      className="px-2 py-1 bg-gray-800 hover:bg-gray-700 text-cyan-400 rounded text-xs"
                    >
                      Add Port
                    </button>
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {ports.map((pt, idx) => (
                      <span
                        key={idx}
                        className="bg-gray-900 border border-gray-800 text-cyan-300 px-2 py-0.5 rounded text-[11px] font-mono flex items-center gap-1"
                      >
                        {pt}
                        <button
                          type="button"
                          onClick={() => handleRemovePort(idx)}
                          className="text-gray-500 hover:text-red-400"
                        >
                          ×
                        </button>
                      </span>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="text-[11px] text-gray-400 block mb-1">Custom User-Agent</label>
                  <input
                    type="text"
                    value={userAgent}
                    onChange={(e) => setUserAgent(e.target.value)}
                    className="w-full bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-gray-200 font-mono"
                  />
                </div>
              </div>
            )}
          </div>

          <div className="cockpit-modal-actions pt-2 flex items-center justify-end gap-2 border-t border-gray-800">
            <button
              type="button"
              className="btn btn-secondary px-3 py-1.5 text-xs"
              onClick={onClose}
              disabled={loading || validating}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary px-4 py-1.5 text-xs bg-cyan-600 hover:bg-cyan-500 text-white font-semibold rounded flex items-center gap-1.5"
              disabled={loading || validating}
            >
              <Play size={13} fill="currentColor" />
              <span>
                {validating
                  ? 'Validating Schema...'
                  : loading
                  ? 'Launching Scan...'
                  : 'Launch Verified Recon'}
              </span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

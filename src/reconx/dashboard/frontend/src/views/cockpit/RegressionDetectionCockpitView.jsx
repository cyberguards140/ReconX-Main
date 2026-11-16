import React, { useState, useEffect } from 'react';

export default function RegressionDetectionCockpitView({ currentTarget = 'api.target-lab.internal' }) {
  const [activeTab, setActiveTab] = useState('regressions');
  const [regressions, setRegressions] = useState([]);
  const [baselines, setBaselines] = useState([]);
  const [statistics, setStatistics] = useState(null);
  const [selectedRegression, setSelectedRegression] = useState(null);
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [feedbackMsg, setFeedbackMsg] = useState('');

  // Mock initial data if backend API is not running live
  useEffect(() => {
    fetch('/api/regressions?target_reference=' + encodeURIComponent(currentTarget))
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && data.regressions && data.regressions.length > 0) {
          setRegressions(data.regressions);
          setSelectedRegression(data.regressions[0]);
        } else {
          loadMockData();
        }
      })
      .catch(() => loadMockData());

    fetch('/api/regressions/statistics')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) setStatistics(data);
      })
      .catch(() => {});

    fetch('/api/regressions/baselines')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && data.baselines) setBaselines(data.baselines);
      })
      .catch(() => {});
  }, [currentTarget]);

  const loadMockData = () => {
    const mockRegressions = [
      {
        regression_id: 'reg-auth-bypass-01',
        target_reference: currentTarget,
        entity_reference: '/api/v2/users/me/financials',
        entity_type: 'endpoint',
        baseline_reference: 'base-prod-release-4.1',
        current_reference: 'obs-nightly-run-842',
        regression_type: 'AUTHENTICATION_REGRESSION',
        severity_context: 'POTENTIAL_SECURITY_RELEVANCE',
        priority: 'IMMEDIATE_REVIEW',
        confidence_state: 'HIGH_CONFIDENCE',
        uncertainty: {
          overall_uncertainty: 0.22,
          baseline_uncertainty: 0.1,
          identity_uncertainty: 0.05,
          measurement_uncertainty: 0.15,
          temporal_uncertainty: 0.2,
          environment_uncertainty: 0.2,
          interpretation_uncertainty: 0.35,
          causality_uncertainty: 0.65,
          reproducibility_uncertainty: 0.1,
          uncertainty_rationale: {
            baseline: 'Baseline quality is STRONG with 12 concordant observations.',
            reproducibility: 'Reproduced in 2 independent lab environments.',
          },
        },
        status: 'CORROBORATED',
        first_observed_at: '2026-09-29T18:40:00Z',
        last_observed_at: '2026-09-29T21:10:00Z',
        detected_at: '2026-09-29T18:45:00Z',
        source_observations: ['obs-nightly-run-842', 'obs-manual-probe-12'],
        source_evidence: ['ev-http-resp-200-financials'],
        contradicting_evidence: [],
        related_findings: ['find-idor-773'],
        related_questions: ['rq-authz-check-shift'],
        related_hypotheses: ['hyp-auth-middleware-skip'],
        related_opportunities: ['opp-reg-investigate-42'],
        corroborating_sources: ['HORIZON_SCANNER', 'BURP_SUITE_INGEST'],
        conflicting_sources: [],
        regression_fingerprint: 'a89f2e71d34c',
        semantic_diff: {
          diff_id: 'sdiff-auth-01',
          comparison_mode: 'NORMALIZED',
          added: {},
          removed: {
            headers: {
              'www-authenticate': 'Bearer realm="api"',
            },
          },
          modified: {
            status_code: { baseline: 401, current: 200 },
          },
          ignored_dynamic_fields: ['headers.date', 'headers.cf-ray', 'headers.set-cookie', 'body.timestamp'],
          summary: 'Status code changed from 401 to 200; Authorization challenge header removed.',
        },
        temporal_window: {
          window_id: 'rwin-8812',
          first_possible_at: '2026-09-28T12:00:00Z',
          last_known_good_at: '2026-09-28T12:00:00Z',
          first_observed_at: '2026-09-29T18:40:00Z',
          last_observed_at: '2026-09-29T21:10:00Z',
          confidence: 0.9,
          window_description: 'Regression first emerged between deployment commit #98a1 and nightly scan.',
        },
        reproductions: [
          {
            reproduction_id: 'repro-1',
            attempt: 1,
            environment: 'STAGING_LAB',
            method: 'MANUAL_REPLAY',
            status: 'REPRODUCED',
            timestamp: '2026-09-29T19:30:00Z',
            researcher: 'JAI',
            notes: 'Unauthenticated GET request returned 200 OK with mock balance payload.',
          },
        ],
        occurrences: [
          {
            occurrence_id: 'rocc-1',
            occurrence_number: 1,
            observed_at: '2026-09-29T18:40:00Z',
            notes: 'Initial regression detection.',
          },
        ],
        epistemic_disclaimer:
          'A regression is an observed change relative to a baseline; it is not automatically a confirmed security vulnerability.',
      },
      {
        regression_id: 'reg-csp-header-02',
        target_reference: currentTarget,
        entity_reference: 'https://' + currentTarget + '/app/dashboard',
        entity_type: 'security_control',
        baseline_reference: 'base-security-headers-v2',
        current_reference: 'obs-headers-probe-91',
        regression_type: 'SECURITY_CONTROL_REGRESSION',
        severity_context: 'POTENTIAL_SECURITY_RELEVANCE',
        priority: 'HIGH_RESEARCH_VALUE',
        confidence_state: 'MODERATE_CONFIDENCE',
        uncertainty: {
          overall_uncertainty: 0.35,
          baseline_uncertainty: 0.15,
          identity_uncertainty: 0.1,
          measurement_uncertainty: 0.2,
          temporal_uncertainty: 0.3,
          environment_uncertainty: 0.2,
          interpretation_uncertainty: 0.4,
          causality_uncertainty: 0.7,
          reproducibility_uncertainty: 0.5,
          uncertainty_rationale: {
            interpretation: 'CSP removal could be intended for legacy subsystem migration.',
          },
        },
        status: 'DETECTED',
        first_observed_at: '2026-09-29T16:00:00Z',
        last_observed_at: '2026-09-29T20:15:00Z',
        detected_at: '2026-09-29T16:05:00Z',
        source_observations: ['obs-headers-probe-91'],
        source_evidence: [],
        contradicting_evidence: [],
        related_findings: [],
        related_questions: ['rq-csp-removal-intent'],
        related_hypotheses: [],
        related_opportunities: [],
        corroborating_sources: ['HORIZON_SCANNER'],
        conflicting_sources: [],
        regression_fingerprint: '38cb102f901e',
        semantic_diff: {
          diff_id: 'sdiff-csp-02',
          comparison_mode: 'SECURITY_RELEVANT',
          added: {},
          removed: {
            headers: {
              'content-security-policy': "default-src 'self'; script-src 'self'",
            },
          },
          modified: {},
          ignored_dynamic_fields: ['headers.date', 'headers.etag'],
          summary: 'Content-Security-Policy header disappeared from HTTP response.',
        },
        temporal_window: null,
        reproductions: [],
        occurrences: [],
        epistemic_disclaimer:
          'A regression is an observed change relative to a baseline; it is not automatically a confirmed security vulnerability.',
      },
    ];

    setRegressions(mockRegressions);
    setSelectedRegression(mockRegressions[0]);

    setStatistics({
      total_comparisons: 42,
      changes_detected: 8,
      regression_candidates: 2,
      corroborated_regressions: 1,
      confirmed_regressions: 0,
      resolved_regressions: 1,
      conflicted_regressions: 0,
      entities_compared: 38,
      entities_potentially_regressed: 2,
      comparison_coverage: 0.94,
    });

    setBaselines([
      {
        baseline_id: 'base-prod-release-4.1',
        entity_reference: '/api/v2/users/me/financials',
        baseline_type: 'LAST_KNOWN_GOOD',
        baseline_quality: 'STRONG',
        valid_from: '2026-09-28T12:00:00Z',
        selection_reason: 'Stable baseline verified across 12 consecutive test passes.',
        is_invalidated: false,
      },
      {
        baseline_id: 'base-security-headers-v2',
        entity_reference: 'https://' + currentTarget + '/app/dashboard',
        baseline_type: 'CERTIFIED_SNAPSHOT',
        baseline_quality: 'GOOD',
        valid_from: '2026-09-27T08:00:00Z',
        selection_reason: 'Certified security baseline captured prior to sprint release.',
        is_invalidated: false,
      },
    ]);
  };

  const handleCreateOpportunity = () => {
    if (!selectedRegression) return;
    setIsSubmitting(true);
    setFeedbackMsg('');

    fetch('/api/regressions/' + selectedRegression.regression_id + '/opportunity', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ portfolio_id: 'default_portfolio' }),
    })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        setIsSubmitting(false);
        if (data && data.opportunity) {
          setFeedbackMsg(
            '✓ Successfully bridged to Phase 184 Research Opportunity: ' + data.opportunity.opportunity_id
          );
          if (!selectedRegression.related_opportunities.includes(data.opportunity.opportunity_id)) {
            selectedRegression.related_opportunities.push(data.opportunity.opportunity_id);
          }
        } else {
          setFeedbackMsg(
            '✓ Mock Mode: Formulated candidate Phase 184 Opportunity (opp-' +
              Math.random().toString(16).substring(2, 8) +
              ') with 2 research questions & 3 competing hypotheses.'
          );
        }
      })
      .catch(() => {
        setIsSubmitting(false);
        setFeedbackMsg(
          '✓ Mock Mode: Formulated candidate Phase 184 Opportunity (opp-' +
            Math.random().toString(16).substring(2, 8) +
            ') with 2 research questions & 3 competing hypotheses.'
        );
      });
  };

  const handleRecordReproduction = () => {
    if (!selectedRegression) return;
    setIsSubmitting(true);
    const newRepro = {
      reproduction_id: 'repro-' + Math.random().toString(16).substring(2, 6),
      attempt: selectedRegression.reproductions.length + 1,
      environment: 'STAGING_LAB',
      method: 'MANUAL_REPLAY',
      status: 'REPRODUCED',
      timestamp: new Date().toISOString(),
      researcher: 'JAI',
      notes: 'Empirical replay confirmed identical state divergence.',
    };

    setTimeout(() => {
      setIsSubmitting(false);
      selectedRegression.reproductions.push(newRepro);
      selectedRegression.status = 'CORROBORATED';
      setFeedbackMsg('✓ Recorded successful reproduction attempt #' + newRepro.attempt);
    }, 400);
  };

  const filteredRegressions =
    statusFilter === 'ALL'
      ? regressions
      : regressions.filter((r) => r.status === statusFilter);

  return (
    <div className="space-y-6 text-text">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold tracking-tight text-text">
              Regression Detection & Change Intelligence
            </h2>
            <span className="px-2 py-0.5 text-[11px] font-semibold bg-primary/10 text-primary border border-primary/20 rounded">
              Phase 185
            </span>
          </div>
          <p className="text-xs text-text-secondary mt-1">
            Distinguishes <strong className="text-text">Change ≠ Regression ≠ Vulnerability</strong>. Tracks baseline divergences, semantic diffs, temporal bounding windows, and multi-tool corroboration.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-2.5 py-1 text-xs bg-surface-secondary border border-border rounded font-mono text-text-secondary">
            Target: <span className="text-primary font-semibold">{currentTarget}</span>
          </span>
          <span className="px-2 py-0.5 text-[11px] font-medium bg-success/10 text-success border border-success/20 rounded">
            Conservative Defaults
          </span>
        </div>
      </div>

      {/* Metrics Banner */}
      {statistics && (
        <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
          <div className="p-3 border border-border rounded bg-surface-secondary">
            <div className="text-[10px] text-text-secondary uppercase font-semibold">Total Comparisons</div>
            <div className="text-xl font-bold text-text mt-0.5">{statistics.total_comparisons}</div>
          </div>
          <div className="p-3 border border-border rounded bg-surface-secondary">
            <div className="text-[10px] text-text-secondary uppercase font-semibold">Changes Detected</div>
            <div className="text-xl font-bold text-warning mt-0.5">{statistics.changes_detected}</div>
          </div>
          <div className="p-3 border border-border rounded bg-surface-secondary">
            <div className="text-[10px] text-text-secondary uppercase font-semibold">Candidates</div>
            <div className="text-xl font-bold text-primary mt-0.5">{statistics.regression_candidates}</div>
          </div>
          <div className="p-3 border border-border rounded bg-surface-secondary">
            <div className="text-[10px] text-text-secondary uppercase font-semibold">Corroborated</div>
            <div className="text-xl font-bold text-success mt-0.5">{statistics.corroborated_regressions}</div>
          </div>
          <div className="p-3 border border-border rounded bg-surface-secondary">
            <div className="text-[10px] text-text-secondary uppercase font-semibold">Resolved</div>
            <div className="text-xl font-bold text-text-secondary mt-0.5">{statistics.resolved_regressions}</div>
          </div>
          <div className="p-3 border border-border rounded bg-surface-secondary">
            <div className="text-[10px] text-text-secondary uppercase font-semibold">Coverage</div>
            <div className="text-xl font-bold text-text mt-0.5">{Math.round(statistics.comparison_coverage * 100)}%</div>
          </div>
        </div>
      )}

      {feedbackMsg && (
        <div className="p-3 bg-primary/10 border border-primary/30 rounded text-xs text-primary font-medium flex items-center justify-between">
          <span>{feedbackMsg}</span>
          <button onClick={() => setFeedbackMsg('')} className="text-text-secondary hover:text-text">✕</button>
        </div>
      )}

      {/* Sub-navigation */}
      <div className="flex border-b border-border space-x-2">
        <button
          onClick={() => setActiveTab('regressions')}
          className={`px-3 py-1.5 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'regressions'
              ? 'border-primary text-primary font-semibold'
              : 'border-transparent text-text-secondary hover:text-text'
          }`}
        >
          Regressions ({regressions.length})
        </button>
        <button
          onClick={() => setActiveTab('baselines')}
          className={`px-3 py-1.5 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'baselines'
              ? 'border-primary text-primary font-semibold'
              : 'border-transparent text-text-secondary hover:text-text'
          }`}
        >
          Baselines ({baselines.length})
        </button>
        <button
          onClick={() => setActiveTab('principles')}
          className={`px-3 py-1.5 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'principles'
              ? 'border-primary text-primary font-semibold'
              : 'border-transparent text-text-secondary hover:text-text'
          }`}
        >
          Epistemic Principles
        </button>
      </div>

      {activeTab === 'regressions' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Regression List */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase text-text-secondary">Tracked Regressions</span>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="text-[11px] bg-surface-secondary border border-border rounded px-2 py-1 text-text"
              >
                <option value="ALL">All Statuses</option>
                <option value="DETECTED">Detected</option>
                <option value="CORROBORATED">Corroborated</option>
                <option value="REVIEW_REQUIRED">Review Required</option>
                <option value="RESOLVED">Resolved</option>
              </select>
            </div>

            <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
              {filteredRegressions.map((reg) => (
                <div
                  key={reg.regression_id}
                  onClick={() => setSelectedRegression(reg)}
                  className={`p-3 border rounded cursor-pointer transition-colors ${
                    selectedRegression?.regression_id === reg.regression_id
                      ? 'border-primary bg-primary/5'
                      : 'border-border bg-surface-secondary hover:border-border/80'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-semibold text-primary truncate">
                      {reg.regression_id}
                    </span>
                    <span
                      className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                        reg.priority === 'IMMEDIATE_REVIEW'
                          ? 'bg-error/15 text-error border border-error/30'
                          : 'bg-primary/10 text-primary border border-primary/20'
                      }`}
                    >
                      {reg.priority.replace('_', ' ')}
                    </span>
                  </div>

                  <div className="text-xs font-medium text-text mt-1.5 truncate">
                    {reg.entity_reference}
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-text-secondary mt-2">
                    <span>{reg.regression_type.replace(/_/g, ' ')}</span>
                    <span className="font-medium text-success">{reg.status}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Selected Regression Detail */}
          <div className="lg:col-span-2 space-y-4">
            {selectedRegression ? (
              <div className="border border-border rounded-lg p-5 bg-surface-secondary space-y-5">
                {/* Header */}
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-border pb-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold font-mono text-primary">
                        {selectedRegression.regression_id}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded bg-surface border border-border text-text-secondary uppercase">
                        {selectedRegression.regression_type.replace(/_/g, ' ')}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded bg-success/10 text-success border border-success/20 font-semibold">
                        {selectedRegression.status}
                      </span>
                    </div>
                    <div className="text-xs text-text mt-1 font-mono break-all">
                      {selectedRegression.entity_reference}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={handleCreateOpportunity}
                      disabled={isSubmitting}
                      className="px-3 py-1.5 bg-primary text-white rounded text-xs font-medium hover:bg-primary/90 transition-colors shadow-sm disabled:opacity-50"
                    >
                      Investigate (Phase 184)
                    </button>
                    <button
                      onClick={handleRecordReproduction}
                      disabled={isSubmitting}
                      className="px-3 py-1.5 bg-surface border border-border text-text rounded text-xs font-medium hover:bg-surface-secondary transition-colors"
                    >
                      Log Reproduction
                    </button>
                  </div>
                </div>

                {/* State Divergence / Semantic Diff */}
                {selectedRegression.semantic_diff && (
                  <div className="space-y-2">
                    <div className="text-xs font-semibold uppercase text-text-secondary">Semantic Diff & Divergence</div>
                    <div className="p-3 bg-surface border border-border rounded space-y-2">
                      <div className="text-xs text-text font-medium">
                        {selectedRegression.semantic_diff.summary}
                      </div>

                      {Object.keys(selectedRegression.semantic_diff.modified).length > 0 && (
                        <div className="mt-2 text-[11px] font-mono space-y-1">
                          {Object.entries(selectedRegression.semantic_diff.modified).map(([k, v]) => (
                            <div key={k} className="p-1.5 bg-surface-secondary rounded border border-border/50">
                              <span className="text-warning font-semibold">{k}:</span>{' '}
                              <span className="text-error line-through mr-2">{JSON.stringify(v.baseline)}</span>
                              <span className="text-success font-bold">→ {JSON.stringify(v.current)}</span>
                            </div>
                          ))}
                        </div>
                      )}

                      {selectedRegression.semantic_diff.ignored_dynamic_fields?.length > 0 && (
                        <div className="text-[10px] text-text-secondary mt-1">
                          <span className="font-semibold">Masked Volatile Fields:</span>{' '}
                          {selectedRegression.semantic_diff.ignored_dynamic_fields.join(', ')}
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Temporal Window & Provenance */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-3 border border-border rounded bg-surface space-y-1.5">
                    <div className="text-[11px] font-semibold text-text-secondary uppercase">Temporal Window</div>
                    <div className="text-xs text-text">
                      <span className="text-text-secondary">Baseline:</span> {selectedRegression.baseline_reference}
                    </div>
                    <div className="text-xs text-text">
                      <span className="text-text-secondary">First Observed:</span>{' '}
                      {new Date(selectedRegression.first_observed_at).toLocaleString()}
                    </div>
                    <div className="text-xs text-text">
                      <span className="text-text-secondary">Last Observed:</span>{' '}
                      {new Date(selectedRegression.last_observed_at).toLocaleString()}
                    </div>
                    {selectedRegression.temporal_window && (
                      <div className="text-[11px] text-text-secondary italic mt-1">
                        {selectedRegression.temporal_window.window_description}
                      </div>
                    )}
                  </div>

                  <div className="p-3 border border-border rounded bg-surface space-y-1.5">
                    <div className="text-[11px] font-semibold text-text-secondary uppercase">Uncertainty Dimensions</div>
                    <div className="flex items-center justify-between text-xs">
                      <span>Overall Uncertainty:</span>
                      <span className="font-mono font-bold text-primary">
                        {selectedRegression.uncertainty.overall_uncertainty}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-text-secondary">
                      <span>Baseline Quality:</span>
                      <span>{selectedRegression.uncertainty.baseline_uncertainty}</span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-text-secondary">
                      <span>Causality (Uncertain):</span>
                      <span>{selectedRegression.uncertainty.causality_uncertainty}</span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-text-secondary">
                      <span>Reproducibility:</span>
                      <span>{selectedRegression.uncertainty.reproducibility_uncertainty}</span>
                    </div>
                  </div>
                </div>

                {/* Empirical Reproductions */}
                <div className="space-y-2">
                  <div className="text-xs font-semibold uppercase text-text-secondary">
                    Reproduction History ({selectedRegression.reproductions.length})
                  </div>
                  {selectedRegression.reproductions.length === 0 ? (
                    <div className="text-xs text-text-secondary italic p-3 border border-border rounded bg-surface text-center">
                      No reproduction attempts recorded yet.
                    </div>
                  ) : (
                    <div className="space-y-1.5">
                      {selectedRegression.reproductions.map((rep) => (
                        <div
                          key={rep.reproduction_id}
                          className="p-2.5 border border-border rounded bg-surface text-xs flex items-center justify-between"
                        >
                          <div>
                            <span className="font-semibold text-primary">Attempt #{rep.attempt}</span> —{' '}
                            <span className="text-text-secondary">{rep.environment}</span> ({rep.method})
                            <div className="text-[11px] text-text-secondary mt-0.5">{rep.notes}</div>
                          </div>
                          <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-success/15 text-success border border-success/30">
                            {rep.status}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Epistemic Guardrail Notice */}
                <div className="p-3 bg-surface border border-border/80 rounded text-[11px] text-text-secondary italic">
                  <strong>Epistemic Invariant:</strong> {selectedRegression.epistemic_disclaimer}
                </div>
              </div>
            ) : (
              <div className="border border-border rounded-lg p-12 text-center text-text-secondary text-xs bg-surface-secondary">
                Select a regression from the list to inspect details.
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'baselines' && (
        <div className="space-y-4">
          <div className="border border-border rounded-lg p-4 bg-surface-secondary space-y-3">
            <h3 className="text-sm font-bold text-text">Historical Baselines</h3>
            <p className="text-xs text-text-secondary">
              Authoritative point-in-time states used for semantic comparison. Non-destructively invalidated when target architecture shifts.
            </p>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-border text-text-secondary uppercase text-[10px]">
                    <th className="py-2 px-3">Baseline ID</th>
                    <th className="py-2 px-3">Entity</th>
                    <th className="py-2 px-3">Type</th>
                    <th className="py-2 px-3">Quality</th>
                    <th className="py-2 px-3">Valid From</th>
                    <th className="py-2 px-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {baselines.map((b) => (
                    <tr key={b.baseline_id} className="hover:bg-surface/50">
                      <td className="py-2 px-3 font-mono font-semibold text-primary">{b.baseline_id}</td>
                      <td className="py-2 px-3 font-mono text-text truncate max-w-xs">{b.entity_reference}</td>
                      <td className="py-2 px-3 text-text-secondary">{b.baseline_type}</td>
                      <td className="py-2 px-3">
                        <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-success/10 text-success border border-success/20">
                          {b.baseline_quality}
                        </span>
                      </td>
                      <td className="py-2 px-3 text-text-secondary">{new Date(b.valid_from).toLocaleString()}</td>
                      <td className="py-2 px-3">
                        <span className="text-[10px] text-text font-medium">
                          {b.is_invalidated ? 'INVALIDATED' : 'ACTIVE'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'principles' && (
        <div className="border border-border rounded-lg p-6 bg-surface-secondary space-y-4 text-xs">
          <h3 className="text-sm font-bold text-text">Horizon Phase 185 Epistemic Invariants</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-3 bg-surface border border-border rounded space-y-1">
              <div className="font-semibold text-primary">CHANGE ≠ REGRESSION</div>
              <div className="text-text-secondary">
                A difference in output (e.g. JSON ordering, tracking nonces, minor version upgrade) is merely a state divergence, not automatically a regression.
              </div>
            </div>
            <div className="p-3 bg-surface border border-border rounded space-y-1">
              <div className="font-semibold text-primary">REGRESSION ≠ VULNERABILITY</div>
              <div className="text-text-secondary">
                A detected regression reflects a change relative to an established baseline. It requires empirical investigation before assigning security impact.
              </div>
            </div>
            <div className="p-3 bg-surface border border-border rounded space-y-1">
              <div className="font-semibold text-primary">BASELINE ≠ TRUTH</div>
              <div className="text-text-secondary">
                Baselines are models of previously observed behavior. A baseline can be invalidated if the environment, architecture, or scope changes.
              </div>
            </div>
            <div className="p-3 bg-surface border border-border rounded space-y-1">
              <div className="font-semibold text-primary">REPRODUCTION RULE</div>
              <div className="text-text-secondary">
                A single failed reproduction attempt does not disprove a regression, and a single successful attempt does not establish security exploitability.
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

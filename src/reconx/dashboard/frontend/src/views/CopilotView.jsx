import React, { useState, useEffect, useRef } from 'react';
import { 
  Bot, 
  Send, 
  Plus, 
  FileDown, 
  Sparkles, 
  ShieldCheck, 
  Hash, 
  Copy, 
  Check, 
  Clock, 
  Trash2 
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function CopilotView({ activeProject }) {
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [showReportModal, setShowReportModal] = useState(false);
  const [reportDraft, setReportDraft] = useState(null);
  const [drafting, setDrafting] = useState(false);
  const [copied, setCopied] = useState(false);
  const messagesEndRef = useRef(null);

  const fetchSessions = async () => {
    if (!activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/copilot/sessions`);
      if (res.ok) {
        const data = await res.json();
        setSessions(data);
        if (!activeSession && data.length > 0) {
          setActiveSession(data[0]);
        }
      }
    } catch (err) {
      console.error('Failed to load copilot sessions:', err);
    }
  };

  const fetchMessages = async (sessId) => {
    if (!sessId || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/copilot/sessions/${sessId}/messages`);
      if (res.ok) {
        setMessages(await res.json());
      }
    } catch (err) {
      console.error('Failed to load messages:', err);
    }
  };

  useEffect(() => {
    fetchSessions();
  }, [activeProject?.id]);

  useEffect(() => {
    if (activeSession?.id) {
      fetchMessages(activeSession.id);
    }
  }, [activeSession?.id]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleCreateSession = async () => {
    if (!activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/copilot/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: `Copilot Session #${sessions.length + 1}` }),
      });
      if (res.ok) {
        const created = await res.json();
        setSessions([created, ...sessions]);
        setActiveSession(created);
        setMessages([]);
      }
    } catch (err) {
      console.error('Failed to create session:', err);
    }
  };

  const handleSendMessage = async (e) => {
    e?.preventDefault();
    if (!inputMessage.trim() || !activeProject?.id) return;

    let targetSession = activeSession;
    if (!targetSession) {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/copilot/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: inputMessage.slice(0, 30) }),
      });
      if (res.ok) {
        targetSession = await res.json();
        setSessions([targetSession, ...sessions]);
        setActiveSession(targetSession);
      }
    }

    const currentMsg = inputMessage;
    setInputMessage('');
    setSending(true);

    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/copilot/sessions/${targetSession.id}/messages`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: currentMsg }),
      });
      if (res.ok) {
        await fetchMessages(targetSession.id);
      }
    } catch (err) {
      console.error('Failed to send message:', err);
    } finally {
      setSending(false);
    }
  };

  const handleDraftReport = async () => {
    if (!activeProject?.id) return;
    setDrafting(true);
    setShowReportModal(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/copilot/report/draft`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ finding_ids: [] }),
      });
      if (res.ok) {
        setReportDraft(await res.json());
      }
    } catch (err) {
      console.error('Failed to draft report:', err);
    } finally {
      setDrafting(false);
    }
  };

  const handleCopyReport = () => {
    if (!reportDraft) return;
    const text = `# ${reportDraft.title}\n\n${reportDraft.summary}\n\n${reportDraft.vulnerability_details}\n\n## Reproduction Steps\n${reportDraft.reproduction_steps.join('\n')}\n\n## Remediation\n${reportDraft.remediation_guidance}`;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (!activeProject) {
    return (
      <div style={{ padding: '32px', textAlign: 'center', color: '#94a3b8' }}>
        Please select a project to chat with Analyst Copilot.
      </div>
    );
  }

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', display: 'flex', gap: '24px', height: 'calc(100vh - 80px)' }}>
      {/* Sessions Sidebar */}
      <div style={{ width: '280px', display: 'flex', flexDirection: 'column', gap: '12px', background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2 style={{ fontSize: '0.95rem', fontWeight: 'bold', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Bot size={16} className="text-cyan-400" /> Copilot Sessions
          </h2>
          <button
            onClick={handleCreateSession}
            style={{ padding: '4px 8px', background: '#2563eb', color: '#fff', borderRadius: '4px', border: 'none', fontSize: '0.75rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '2px' }}
          >
            <Plus size={12} /> New
          </button>
        </div>

        <button
          onClick={handleDraftReport}
          style={{ padding: '8px', background: '#1e293b', border: '1px solid #334155', color: '#38bdf8', borderRadius: '6px', fontSize: '0.8rem', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px' }}
        >
          <FileDown size={14} /> Draft Bounty Report
        </button>

        {/* Sessions list */}
        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {sessions.map((s) => (
            <div
              key={s.id}
              onClick={() => setActiveSession(s)}
              style={{
                padding: '8px 10px',
                borderRadius: '6px',
                background: activeSession?.id === s.id ? '#1e293b' : '#0b0f19',
                border: activeSession?.id === s.id ? '1px solid #38bdf8' : '1px solid #1e293b',
                color: '#f8fafc',
                fontSize: '0.8rem',
                cursor: 'pointer',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis'
              }}
            >
              {s.title}
            </div>
          ))}
        </div>
      </div>

      {/* Main Chat Interface */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
        {/* Chat Header */}
        <div style={{ borderBottom: '1px solid #1e293b', paddingBottom: '12px', marginBottom: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h1 style={{ fontSize: '1.1rem', fontWeight: 'bold', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Sparkles size={18} className="text-cyan-400" /> Analyst Copilot — {activeProject.name}
            </h1>
            <p style={{ color: '#94a3b8', fontSize: '0.75rem' }}>Grounded in project evidence, attack paths, and program policy.</p>
          </div>
          <span style={{ fontSize: '0.75rem', color: '#10b981', display: 'flex', alignItems: 'center', gap: '4px' }}>
            <ShieldCheck size={14} /> Policy Scoped
          </span>
        </div>

        {/* Messages Scroll Area */}
        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px', paddingRight: '8px' }}>
          {messages.length === 0 ? (
            <div style={{ margin: 'auto', textAlign: 'center', color: '#94a3b8', maxWidth: '400px' }}>
              <Bot size={36} className="text-cyan-400" style={{ margin: '0 auto 12px' }} />
              <div style={{ color: '#f8fafc', fontWeight: '600', marginBottom: '6px' }}>How can I assist your investigation?</div>
              <div style={{ fontSize: '0.8rem' }}>
                Ask questions about vulnerabilities, attack path choke points, or request an evidence-grounded report draft.
              </div>
            </div>
          ) : (
            messages.map((m) => {
              const isUser = m.role === 'user';
              let citations = [];
              let suggested = [];
              try { citations = JSON.parse(m.evidence_references_json || '[]'); } catch (e) {}
              try { suggested = JSON.parse(m.suggested_actions_json || '[]'); } catch (e) {}

              return (
                <div
                  key={m.id}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: isUser ? 'flex-end' : 'flex-start',
                    gap: '4px'
                  }}
                >
                  <div
                    style={{
                      maxWidth: '75%',
                      padding: '12px 16px',
                      borderRadius: isUser ? '12px 12px 2px 12px' : '12px 12px 12px 2px',
                      background: isUser ? '#2563eb' : '#0b0f19',
                      border: isUser ? 'none' : '1px solid #223049',
                      color: '#f8fafc',
                      fontSize: '0.875rem',
                      lineHeight: '1.5',
                      whiteSpace: 'pre-wrap'
                    }}
                  >
                    {m.content}

                    {/* Evidence Citations */}
                    {citations.length > 0 && (
                      <div style={{ marginTop: '10px', paddingTop: '8px', borderTop: '1px solid rgba(255,255,255,0.1)', display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                        {citations.map((c, idx) => (
                          <span
                            key={idx}
                            style={{
                              fontSize: '0.7rem',
                              background: 'rgba(56,189,248,0.15)',
                              color: '#38bdf8',
                              padding: '2px 6px',
                              borderRadius: '4px',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '2px'
                            }}
                          >
                            <Hash size={10} /> {c.hash ? c.hash.slice(0, 8) : c.id}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Suggested Next Actions */}
                  {!isUser && suggested.length > 0 && (
                    <div style={{ display: 'flex', gap: '6px', marginTop: '4px' }}>
                      {suggested.map((act, idx) => (
                        <button
                          key={idx}
                          onClick={() => setInputMessage(act.label)}
                          style={{
                            fontSize: '0.7rem',
                            padding: '3px 8px',
                            borderRadius: '4px',
                            background: '#1e293b',
                            border: '1px solid #334155',
                            color: '#94a3b8',
                            cursor: 'pointer'
                          }}
                        >
                          {act.label}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              );
            })
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar */}
        <form onSubmit={handleSendMessage} style={{ marginTop: '16px', display: 'flex', gap: '8px' }}>
          <input
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            placeholder="Ask Copilot about security state, root causes, or next steps..."
            style={{
              flex: 1,
              padding: '10px 14px',
              background: '#0b0f19',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#f8fafc',
              fontSize: '0.875rem'
            }}
          />
          <button
            type="submit"
            disabled={sending || !inputMessage.trim()}
            style={{
              padding: '10px 18px',
              background: '#2563eb',
              color: '#fff',
              fontWeight: '600',
              borderRadius: '6px',
              border: 'none',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Send size={14} /> {sending ? 'Thinking...' : 'Send'}
          </button>
        </form>
      </div>

      {/* Report Draft Modal */}
      {showReportModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.75)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 60 }}>
          <div style={{ background: '#131c2e', border: '1px solid #334155', borderRadius: '8px', padding: '24px', width: '680px', maxHeight: '80vh', display: 'flex', flexDirection: 'column' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h2 style={{ fontSize: '1.1rem', fontWeight: 'bold', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <FileDown size={18} className="text-cyan-400" /> Automated Report Draft
              </h2>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={handleCopyReport}
                  disabled={!reportDraft}
                  style={{ display: 'flex', alignItems: 'center', gap: '4px', padding: '4px 10px', background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', borderRadius: '4px', fontSize: '0.75rem', cursor: 'pointer' }}
                >
                  {copied ? <Check size={12} className="text-green-400" /> : <Copy size={12} />}
                  {copied ? 'Copied' : 'Copy Markdown'}
                </button>
                <button
                  onClick={() => setShowReportModal(false)}
                  style={{ padding: '4px 8px', background: 'transparent', border: '1px solid #334155', color: '#94a3b8', borderRadius: '4px', fontSize: '0.75rem', cursor: 'pointer' }}
                >
                  Close
                </button>
              </div>
            </div>

            <div style={{ flex: 1, overflowY: 'auto', background: '#0b0f19', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px', color: '#cbd5e1', fontSize: '0.85rem' }}>
              {drafting ? (
                <div style={{ textAlign: 'center', padding: '32px', color: '#94a3b8' }}>Synthesizing grounded vulnerability report...</div>
              ) : reportDraft ? (
                <div>
                  <h3 style={{ color: '#f8fafc', fontWeight: 'bold', fontSize: '1rem', marginBottom: '8px' }}>{reportDraft.title}</h3>
                  <p style={{ marginBottom: '12px', lineHeight: '1.4' }}>{reportDraft.summary}</p>
                  <div style={{ whiteSpace: 'pre-wrap', marginBottom: '12px' }}>{reportDraft.vulnerability_details}</div>
                  <h4 style={{ color: '#f59e0b', fontWeight: 'bold', marginTop: '12px', marginBottom: '6px' }}>Reproduction Steps:</h4>
                  <ul style={{ paddingLeft: '20px', marginBottom: '12px' }}>
                    {reportDraft.reproduction_steps?.map((st, i) => (
                      <li key={i}>{st}</li>
                    ))}
                  </ul>
                  <h4 style={{ color: '#38bdf8', fontWeight: 'bold', marginTop: '12px', marginBottom: '6px' }}>Remediation:</h4>
                  <div style={{ whiteSpace: 'pre-wrap', marginBottom: '12px' }}>{reportDraft.remediation_guidance}</div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8', borderTop: '1px solid #1e293b', paddingTop: '8px' }}>
                    {reportDraft.program_policy_compliance_notes}
                  </div>
                </div>
              ) : (
                <div>No report content available.</div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

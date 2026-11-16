import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, HashRouter } from 'react-router-dom'
import './index.css'
import App from './App.jsx'
import ErrorBoundary from './ErrorBoundary.jsx'

// Global fetch transparent interceptor to support file:// protocol and custom API base
if (typeof window !== 'undefined' && window.fetch) {
  const originalFetch = window.fetch;
  window.fetch = function(input, init) {
    let url = typeof input === 'string' ? input : (input instanceof Request ? input.url : String(input));
    const base = window.__HORIZON_API_BASE__ || (window.location.protocol === 'file:' || !window.location.host ? 'http://127.0.0.1:8000' : '');
    if (base && typeof url === 'string' && url.startsWith('/api')) {
      const resolved = `${base.replace(/\/+$/, '')}/${url.replace(/^\/+/, '')}`;
      if (input instanceof Request) {
        input = new Request(resolved, input);
      } else {
        input = resolved;
      }
    }
    return originalFetch.call(this, input, init);
  };
}

const RouterComponent = typeof window !== 'undefined' && window.location.protocol === 'file:' ? HashRouter : BrowserRouter;

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ErrorBoundary>
      <RouterComponent>
        <App />
      </RouterComponent>
    </ErrorBoundary>
  </StrictMode>,
)

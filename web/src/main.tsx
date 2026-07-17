import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { AgentGuide } from './agent-guide/AgentGuide.tsx'

const Page = window.location.pathname === '/agent-guide' ? AgentGuide : App

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Page />
  </StrictMode>,
)

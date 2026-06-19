"""
ArchonFlow — Streamlit Oversight Dashboard.

Real-time dashboard for:
- Submitting new workflows
- Observing agent activity
- Managing Oversight approval gates
- Viewing agent memory
"""

from __future__ import annotations

import json
import os
import httpx
import streamlit as st

# =============================================================================
# Configuration
# =============================================================================

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8001/api/v1")

st.set_page_config(
    page_title="ArchonFlow — Oversight Dashboard",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Initialize Session State
if "current_page" not in st.session_state:
    st.session_state.current_page = "Home"

# =============================================================================
# Custom CSS (Premium Modern Aesthetics)
# =============================================================================

st.markdown("""
<style>
    /* Hide Streamlit default header/menu bar */
    header[data-testid="stHeader"] {
        display: none !important;
    }

    /* Hide Sidebar & Collapsed Sidebar icon */
    [data-testid="collapsedControl"] {
        display: none !important;
    }
    section[data-testid="stSidebar"] {
        display: none !important;
    }

    /* Make application take full width and add proper top spacing */
    .block-container {
        padding-top: 3.5rem !important;
        padding-bottom: 2rem !important;
        max-width: 92% !important;
    }

    /* Dark theme enhancements */
    .stApp {
        background: radial-gradient(circle at 50% 0%, #171728 0%, #0d0d15 100%);
        color: #f1f5f9;
        font-family: 'Outfit', 'Inter', sans-serif;
    }

    /* Metric & Navigation Card design */
    .metric-card {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        backdrop-filter: blur(10px);
    }

    .nav-card {
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 14px;
        padding: 24px;
        text-align: center;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        margin-bottom: -10px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    }
    .nav-card:hover {
        border-color: rgba(99, 102, 241, 0.4);
        background: rgba(99, 102, 241, 0.03);
        transform: translateY(-3px);
        box-shadow: 0 10px 25px rgba(99, 102, 241, 0.1);
    }

    /* Status badges */
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .status-pending { background: #fbbf24; color: #1a1a2e; }
    .status-running { background: #60a5fa; color: #1a1a2e; }
    .status-waiting { background: #f97316; color: #1a1a2e; }
    .status-completed { background: #10b981; color: white; }
    .status-failed { background: #ef4444; color: white; }

    /* Agent & Approval cards */
    .agent-card {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.04), rgba(168, 85, 247, 0.04));
        border: 1px solid rgba(99, 102, 241, 0.12);
        border-radius: 14px;
        padding: 22px;
        margin: 16px 0;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15);
    }

    .approval-card {
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.04), rgba(239, 68, 68, 0.04));
        border: 1px solid rgba(245, 158, 11, 0.15);
        border-radius: 14px;
        padding: 22px;
        margin: 16px 0;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15);
    }

    /* Button overrides */
    div.stButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
    }

    /* Access Panel button specifically */
    div.stButton > button[key^="btn_"] {
        background: linear-gradient(90deg, #6366f1, #8b5cf6) !important;
        color: white !important;
        border: none !important;
        padding: 10px 0 !important;
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3) !important;
    }
    div.stButton > button[key^="btn_"]:hover {
        background: linear-gradient(90deg, #4f46e5, #7c3aed) !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 15px rgba(99, 102, 241, 0.4) !important;
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# API Client
# =============================================================================

def api_get(endpoint: str) -> dict | list | None:
    """Make a GET request to the ArchonFlow API."""
    try:
        response = httpx.get(f"{API_BASE_URL}{endpoint}", timeout=10.0)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError:
        return None


def api_post(endpoint: str, data: dict) -> dict | None:
    """Make a POST request to the ArchonFlow API."""
    try:
        response = httpx.post(f"{API_BASE_URL}{endpoint}", json=data, timeout=30.0)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as e:
        st.error(f"API Error: {e}")
        return None


def get_health_badge() -> str:
    """Get HTML health badge representing API server connection status."""
    health = api_get("/health")
    if health:
        return '<span class="status-badge status-completed" style="margin-left: 10px;">🟢 Live</span>'
    return '<span class="status-badge status-failed" style="margin-left: 10px;">🔴 Offline</span>'


# =============================================================================
# Global Navbar (Visible on sub-pages)
# =============================================================================

def render_navbar() -> None:
    """Render a premium top navigation bar."""
    col1, col2, col3, col4, col5, col6, col7 = st.columns([3, 1, 1, 1, 1, 1, 1])

    with col1:
        health_badge = get_health_badge()
        st.markdown(
            f'<div style="display:flex; align-items:center; height:100%;"><h2 style="margin:0; padding:0; background: linear-gradient(90deg, #6366f1, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-weight:800; font-size:1.8rem;">🏛️ ArchonFlow</h2>{health_badge}</div>',
            unsafe_allow_html=True
        )

    pages = [
        ("Home", "🏠 Home"),
        ("Command Center", "🎯 Tasks"),
        ("Agent Registry", "🤖 Agents"),
        ("Approvals", "⏸️ Oversight"),
        ("Memory", "🧠 Memory"),
        ("Workflows", "📊 History")
    ]

    cols = [col2, col3, col4, col5, col6, col7]
    for i, (page_key, label) in enumerate(pages):
        with cols[i]:
            is_active = st.session_state.current_page == page_key
            btn_type = "primary" if is_active else "secondary"
            if st.button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
                st.session_state.current_page = page_key
                st.rerun()


# =============================================================================
# View: Home / Landing Dashboard
# =============================================================================

def render_home() -> None:
    """Render the landing home dashboard with stats and panel cards."""
    health_badge = get_health_badge()
    st.markdown(
        f'<div style="display:flex; align-items:center; margin-bottom: 5px;"><h1 style="background: linear-gradient(90deg, #818cf8, #c084fc); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 2.8rem; font-weight: 800; margin: 0;">🏛️ ArchonFlow Orchestrator</h1>{health_badge}</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<p style="color: #94a3b8; font-size: 1.1rem; margin-top: 0; margin-bottom: 30px;">Next-generation multi-agent gateway with active memory & human oversight controls.</p>',
        unsafe_allow_html=True
    )

    # Overview Metrics
    workflows = api_get("/oversight/workflows") or []
    approvals = api_get("/oversight/approvals") or {"approvals": [], "total": 0}
    active_count = len([w for w in workflows if w.get("status") in ("in_progress", "pending")])
    completed_count = len([w for w in workflows if w.get("status") == "completed"])
    pending_approvals_count = approvals.get("total", 0)

    st.markdown("""
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 20px; margin-bottom: 40px;">
        <div class="metric-card">
            <span style="font-size: 0.85rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; letter-spacing: 0.5px;">Total Runs</span>
            <div style="font-size: 2.2rem; font-weight: 800; color: #ffffff; margin-top: 5px;">""" + str(len(workflows)) + """</div>
        </div>
        <div class="metric-card">
            <span style="font-size: 0.85rem; color: #60a5fa; text-transform: uppercase; font-weight: 600; letter-spacing: 0.5px;">Active Workflows</span>
            <div style="font-size: 2.2rem; font-weight: 800; color: #60a5fa; margin-top: 5px;">""" + str(active_count) + """</div>
        </div>
        <div class="metric-card">
            <span style="font-size: 0.85rem; color: #fbbf24; text-transform: uppercase; font-weight: 600; letter-spacing: 0.5px;">Pending Approvals</span>
            <div style="font-size: 2.2rem; font-weight: 800; color: #fbbf24; margin-top: 5px;">""" + str(pending_approvals_count) + """</div>
        </div>
        <div class="metric-card">
            <span style="font-size: 0.85rem; color: #34d399; text-transform: uppercase; font-weight: 600; letter-spacing: 0.5px;">Completed Runs</span>
            <div style="font-size: 2.2rem; font-weight: 800; color: #34d399; margin-top: 5px;">""" + str(completed_count) + """</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Navigation Cards Grid
    st.markdown("<h3 style='margin-bottom: 20px; font-weight: 700; color: #f8fafc;'>🧭 Control Panel</h3>", unsafe_allow_html=True)
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    nav_items = [
        ("Command Center", "🎯", "Task Engine", "Initiate agent queries, configure workflow parameters, and trigger runs.", "btn_cmd"),
        ("Agent Registry", "🤖", "Agent Cards", "Inspect active specialist profiles, capabilities, and tool availability.", "btn_reg"),
        ("Approvals", "⏸️", "Oversight Gates", "Review and authorize sensitive operations or request checkpoints.", "btn_appr"),
        ("Memory", "🧠", "Memory Store", "Browse, search, and curate cross-session learned agent facts.", "btn_mem"),
        ("Workflows", "📊", "History Logs", "Trace completed execution state graphs, metrics, and generated outputs.", "btn_wf")
    ]
    
    cols = [col1, col2, col3, col4, col5]
    for i, (page_name, icon, title, desc, btn_key) in enumerate(nav_items):
        with cols[i]:
            st.markdown(f"""
            <div class="nav-card">
                <div style="font-size: 2.5rem; margin-bottom: 12px;">{icon}</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: #ffffff; margin-bottom: 8px;">{title}</div>
                <div style="font-size: 0.8rem; color: #94a3b8; line-height: 1.5; min-height: 70px; margin-bottom: 15px;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button("Open Panel", key=btn_key, use_container_width=True):
                st.session_state.current_page = page_name
                st.rerun()


# =============================================================================
# View: Command Center
# =============================================================================

def render_command_center() -> None:
    """Main command center — submit workflows."""
    st.markdown("## 🎯 Task Engine")
    st.markdown("Initiate agent orchestration flows by submitting user queries.")

    # Submit new workflow
    with st.container():
        query = st.text_area(
            "Describe your task / orchestration query",
            placeholder="e.g., Develop a Python script to scan ports and summarize open networks...",
            height=120,
        )
        col1, col2 = st.columns([4, 1])
        with col2:
            if st.button("🚀 Submit Query", type="primary", use_container_width=True):
                if query.strip():
                    with st.spinner("Orchestrating agents..."):
                        result = api_post("/oversight/workflows", {"query": query})
                        if result:
                            st.success(f"✅ Workflow created: {result.get('workflow_id', 'unknown')}")
                            st.json(result)
                else:
                    st.warning("Please enter a task description.")


# =============================================================================
# View: Agent Registry
# =============================================================================

def render_agent_registry() -> None:
    """Display all registered agents and their A2A Agent Cards."""
    st.markdown("## 🤖 Agent Registry (A2A)")
    st.markdown("Inspect registered agents publishing cards detailing their roles and capabilities.")

    agents = api_get("/agents")
    if not agents:
        st.info("No agents registered. Start the API server first.")
        return

    for agent in agents:
        with st.container():
            st.markdown(f"""
            <div class="agent-card">
                <h3 style="margin-top:0; color:#818cf8;">{agent.get('name', 'Unknown')} <span style="font-size:0.95rem; color:#94a3b8; font-weight:normal;">({agent.get('role', 'unknown')})</span></h3>
                <p style="color:#e2e8f0; font-size:0.95rem; line-height:1.5; margin-bottom:15px;">{agent.get('description', 'No description')}</p>
                <div style="display:grid; grid-template-columns: 120px 1fr; gap:8px; font-size:0.85rem;">
                    <strong>Capabilities:</strong> <span>{', '.join(agent.get('capabilities', []))}</span>
                    <strong>Tools:</strong> <span>{', '.join(agent.get('tools', []))}</span>
                    <strong>Status:</strong> <span><span class="status-badge status-{'running' if agent.get('status') == 'running' else 'completed'}">{agent.get('status', 'idle')}</span></span>
                </div>
            </div>
            """, unsafe_allow_html=True)


# =============================================================================
# View: Approvals
# =============================================================================

def render_approvals() -> None:
    """Display and manage Human Oversight approval requests."""
    st.markdown("## ⏸️ Pending Approvals")
    st.markdown("Review and authorize actions requested by agents at human oversight checkpoints.")

    approvals_data = api_get("/oversight/approvals")
    if not approvals_data or not approvals_data.get("approvals"):
        st.info("🎉 No pending approvals. All gates are clear!")
        return

    for approval in approvals_data["approvals"]:
        with st.container():
            st.markdown(f"""
            <div class="approval-card">
                <h4 style="margin-top:0; color:#fbbf24; display:flex; align-items:center;">🔔 {approval.get('checkpoint_name', 'Checkpoint')}</h4>
                <p style="color:#e2e8f0; font-size:0.95rem;"><strong>Summary:</strong> {approval.get('summary', 'No summary')}</p>
                <p style="color:#94a3b8; font-size:0.85rem; margin-bottom:15px;"><strong>Task ID:</strong> {approval.get('task_id', 'unknown')}</p>
            </div>
            """, unsafe_allow_html=True)

            col1, col2, col3 = st.columns([1, 1, 2])

            with col1:
                if st.button("✅ Approve Action", key=f"approve_{approval.get('request_id')}", use_container_width=True):
                    result = api_post("/oversight/approvals", {
                        "request_id": approval["request_id"],
                        "decision": "approved",
                    })
                    if result:
                        st.success("Approved!")
                        st.rerun()

            with col2:
                if st.button("❌ Reject Action", key=f"reject_{approval.get('request_id')}", use_container_width=True):
                    feedback = st.text_input(
                        "Provide feedback / adjustment instructions",
                        key=f"feedback_{approval.get('request_id')}",
                    )
                    result = api_post("/oversight/approvals", {
                        "request_id": approval["request_id"],
                        "decision": "rejected",
                        "feedback": feedback,
                    })
                    if result:
                        st.warning("Rejected.")
                        st.rerun()

            st.divider()


# =============================================================================
# View: Memory
# =============================================================================

def render_memory() -> None:
    """Memory management interface for Human Oversight curation."""
    st.markdown("## 🧠 Agent Memory Store")
    st.markdown("Browse, search, and manage facts retained by the persistent memory layer.")

    st.info(
        "Memory curation interface — view, search, and manage what agents remember. "
        "Connect a Mem0 API key or local Qdrant to enable live memory queries."
    )

    # Search memories
    with st.expander("🔍 Search Memories", expanded=True):
        search_query = st.text_input("Search query", placeholder="e.g., user preferences")
        if st.button("Search") and search_query:
            st.info(f"Searching for: '{search_query}'... (Connect memory store for live results)")


# =============================================================================
# View: Workflows (History)
# =============================================================================

def render_workflows() -> None:
    """Display all workflows and their detailed status."""
    st.markdown("## 📊 Workflows History")
    st.markdown("Trace status logs, step progressions, and final outputs of submitted runs.")

    workflows = api_get("/oversight/workflows") or []
    if not workflows:
        st.info("No workflows found. Submit a task from the Command Center first.")
        return

    for wf in workflows:
        status = wf.get("status", "unknown")
        status_class = {
            "pending": "pending",
            "in_progress": "running",
            "awaiting_approval": "waiting",
            "completed": "completed",
            "failed": "failed",
        }.get(status, "pending")

        with st.expander(f"📋 Workflow {wf.get('workflow_id', 'unknown')[:12]}... — {status.upper()}"):
            st.markdown(f"""
            <div style="font-size:0.95rem; line-height:1.6; margin-bottom:15px;">
                <strong>Status:</strong> <span class="status-badge status-{status_class}">{status}</span><br/>
                <strong>Current Graph Node:</strong> {wf.get('current_step', 'unknown')}<br/>
                <strong>Decomposed Tasks:</strong> {wf.get('task_count', 0)} total, {wf.get('completed_tasks', 0)} completed<br/>
                <strong>Pending Checkpoint Approvals:</strong> {wf.get('pending_approvals', 0)}
            </div>
            """, unsafe_allow_html=True)

            if wf.get("final_output"):
                st.markdown("### Output Result")
                st.code(wf["final_output"], language="markdown")


# =============================================================================
# Main Router Execution
# =============================================================================

if st.session_state.current_page == "Home":
    render_home()
else:
    render_navbar()
    st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)
    
    if st.session_state.current_page == "Command Center":
        render_command_center()
    elif st.session_state.current_page == "Agent Registry":
        render_agent_registry()
    elif st.session_state.current_page == "Approvals":
        render_approvals()
    elif st.session_state.current_page == "Memory":
        render_memory()
    elif st.session_state.current_page == "Workflows":
        render_workflows()
    
    # Bottom margin/padding
    st.markdown('<div style="height: 40px;"></div>', unsafe_allow_html=True)

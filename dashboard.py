import streamlit as st
import matplotlib.pyplot as plt
import time
import json
import hashlib
import os
import pandas as pd
from datetime import datetime
from collections import Counter, deque
import tempfile

from web_log_analyzer import WebServerLogAnalyzer

# ==================================================
# CONFIG
# ==================================================
DEFAULT_LOG_FILE = "logs/server.log"
USERS_FILE = "users.json"
REFRESH_SECONDS = 5
MAX_POINTS = 15

# ==================================================
# PAGE CONFIG
# ==================================================
st.set_page_config(
    page_title="Web Server Log Analyzer",
    page_icon="📊",
    layout="wide"
)

# ==================================================
# SESSION STATE
# ==================================================
defaults = {
    "authenticated": False,
    "username": None,
    "role": "user",
    "dark_mode": False,
    "show_register": False,
    "view": "Dashboard Overview",
    "hist_time": [],
    "hist_req": [],
    "hist_err": [],
    "active_log_path": DEFAULT_LOG_FILE,
    "live_logs": []
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ==================================================
# SIDEBAR
# ==================================================
st.sidebar.title("⚙️ Menu")

if st.session_state.authenticated:
    menu = ["Dashboard Overview", "Charts & Graphs", "Download Reports"]
    if st.session_state.role == "admin":
        menu.append("Admin Analytics")

    st.session_state.view = st.sidebar.radio("Navigate", menu)
    st.sidebar.divider()

    # ---------- UPLOAD LOG ----------
    st.sidebar.subheader("📤 Upload Log File")
    uploaded_file = st.sidebar.file_uploader("Upload server log", type=["log", "txt"])

    if uploaded_file:
        tmp = tempfile.NamedTemporaryFile(delete=False)
        tmp.write(uploaded_file.read())
        tmp.close()

        st.session_state.active_log_path = tmp.name
        st.session_state.hist_time.clear()
        st.session_state.hist_req.clear()
        st.session_state.hist_err.clear()
        st.session_state.live_logs.clear()

        st.sidebar.success("Uploaded log file is now active")

    # ---------- RESET ----------
    if st.sidebar.button("🔄 Refresh / Reset Dashboard"):
        st.session_state.active_log_path = DEFAULT_LOG_FILE
        st.session_state.hist_time.clear()
        st.session_state.hist_req.clear()
        st.session_state.hist_err.clear()
        st.session_state.live_logs.clear()
        st.rerun()

    if st.sidebar.button("🚪 Logout"):
        st.session_state.clear()
        st.rerun()

st.sidebar.toggle("🌙 Dark Mode", key="dark_mode")

# ==================================================
# THEME
# ==================================================
if st.session_state.dark_mode:
    bg, text, card = "#0e1117", "#ffffff", "#1f2937"
    plt.style.use("dark_background")
else:
    bg, text, card = "#f5f7fa", "#111827", "#ffffff"
    plt.style.use("default")

st.markdown(f"""
<style>
body,.stApp {{ background:{bg}; color:{text}; }}
.metric-card {{
    background:{card};
    padding:20px;
    border-radius:16px;
    text-align:center;
}}
.metric-value {{ font-size:32px; font-weight:700; }}
</style>
""", unsafe_allow_html=True)

# ==================================================
# AUTH HELPERS
# ==================================================
def load_users():
    return json.load(open(USERS_FILE)) if os.path.exists(USERS_FILE) else {}

def save_users(users):
    json.dump(users, open(USERS_FILE, "w"), indent=4)

def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()

users = load_users()

# ==================================================
# AUTH UI
# ==================================================
if not st.session_state.authenticated:

    if not st.session_state.show_register:
        st.title("🔐 Login")
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")

        c1, c2 = st.columns(2)

        with c1:
            if st.button("Login", width="stretch"):
                if u in users:
                    data = users[u]
                    valid = data["password"] == hash_password(p) if isinstance(data, dict) else data == hash_password(p)
                    role = data.get("role", "user") if isinstance(data, dict) else "user"

                    if valid:
                        st.session_state.authenticated = True
                        st.session_state.username = u
                        st.session_state.role = role
                        st.session_state.view = "Dashboard Overview"  # 🔑 FIX
                        st.rerun()
                    else:
                        st.error("Invalid credentials")
                else:
                    st.error("Invalid credentials")

        with c2:
            if st.button("Create new account", width="stretch"):
                st.session_state.show_register = True
                st.rerun()

        st.stop()

    else:
        st.title("📝 Create Account")
        nu = st.text_input("New Username")
        np = st.text_input("Password", type="password")
        cp = st.text_input("Confirm Password", type="password")

        c1, c2 = st.columns(2)

        with c1:
            if st.button("Register", width="stretch"):
                if nu in users:
                    st.error("User already exists")
                elif np != cp:
                    st.error("Passwords do not match")
                else:
                    users[nu] = {"password": hash_password(np), "role": "user"}
                    save_users(users)
                    st.success("Account created")
                    st.session_state.show_register = False
                    st.rerun()

        with c2:
            if st.button("Back to Login", width="stretch"):
                st.session_state.show_register = False
                st.rerun()

        st.stop()

# ==================================================
# LOG SOURCE
# ==================================================
if not os.path.exists(st.session_state.active_log_path):
    if os.path.exists(DEFAULT_LOG_FILE):
        st.session_state.active_log_path = DEFAULT_LOG_FILE
    else:
        st.error("No log file found")
        st.stop()

# ==================================================
# LIVE LOG TAIL
# ==================================================
def tail_log(path, n=30):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return list(deque(f, maxlen=n))
    except:
        return []

# ==================================================
# ANALYZE LOG
# ==================================================
analyzer = WebServerLogAnalyzer(st.session_state.active_log_path)
result = analyzer.analyze()

stats = result["statistics"]
errors = result["errors"]
summary = result["summary"]

total_requests = stats.get("total_requests", 0)
server_errors = stats.get("server_errors", 0)
error_rate = (server_errors / max(total_requests, 1)) * 100
health_score = max(0, int(100 - error_rate))

# ==================================================
# HISTORY (ABSOLUTE)
# ==================================================
now = datetime.now().strftime("%H:%M:%S")
st.session_state.hist_time.append(now)
st.session_state.hist_req.append(total_requests)
st.session_state.hist_err.append(server_errors)

st.session_state.hist_time = st.session_state.hist_time[-MAX_POINTS:]
st.session_state.hist_req = st.session_state.hist_req[-MAX_POINTS:]
st.session_state.hist_err = st.session_state.hist_err[-MAX_POINTS:]

st.session_state.live_logs = tail_log(st.session_state.active_log_path)

# ==================================================
# DASHBOARD OVERVIEW
# ==================================================
if st.session_state.view == "Dashboard Overview":
    st.title("📊 Dashboard Overview")

    cols = st.columns(4)
    for c, l, v in zip(
        cols,
        ["Total Requests", "Server Errors", "Error Rate", "Health Score"],
        [total_requests, server_errors, f"{error_rate:.2f}%", health_score]
    ):
        c.markdown(f"<div class='metric-card'>{l}<div class='metric-value'>{v}</div></div>", unsafe_allow_html=True)

    st.markdown("### 📡 Live Log Stream")
    box = st.container(border=True)

    for line in st.session_state.live_logs:
        if "500" in line:
            box.markdown(f"🔴 `{line.strip()}`")
        elif "404" in line:
            box.markdown(f"🟠 `{line.strip()}`")
        else:
            box.markdown(f"🟢 `{line.strip()}`")

# ==================================================
# CHARTS
# ==================================================
elif st.session_state.view == "Charts & Graphs":
    st.title("📈 Charts & Graphs")

    chart = st.selectbox("Select Chart", [
        "Traffic vs Errors",
        "HTTP Status Distribution",
        "Requests vs Errors (Pie)",
        "Top Error IPs",
        "Top Error Endpoints",
        "Error Trend"
    ])

    fig, ax = plt.subplots()
    ax.set_facecolor(card)
    fig.patch.set_facecolor(card)

    ax.tick_params(colors=text)
    for spine in ax.spines.values():
        spine.set_color(text)

    if chart == "Traffic vs Errors":
        ax.plot(st.session_state.hist_time, st.session_state.hist_req, marker="o", label="Requests")
        ax.plot(st.session_state.hist_time, st.session_state.hist_err, marker="o", label="Errors")
        ax.legend()

    elif chart == "HTTP Status Distribution":
        d = {k.replace("status_", ""): v for k, v in stats.items() if k.startswith("status_")}
        if d:
            ax.bar(d.keys(), d.values())

    elif chart == "Requests vs Errors (Pie)":
        ax.pie([total_requests - server_errors, server_errors],
               labels=["Success", "Errors"], autopct="%1.1f%%")

    elif chart == "Top Error IPs":
        ip = Counter(e["line_preview"].split()[0] for e in errors if e["line_preview"].split())
        if ip:
            ips, cnts = zip(*ip.most_common(5))
            ax.barh(ips, cnts)
            ax.invert_yaxis()

    elif chart == "Top Error Endpoints":
        ep = Counter()
        for e in errors:
            for t in e["line_preview"].split():
                if t.startswith("/"):
                    ep[t] += 1
                    break

        if ep:
            eps, cnts = zip(*ep.most_common(5))
            ax.barh(eps, cnts)
            ax.invert_yaxis()
        else:
            ax.text(0.5, 0.5, "No error endpoints found", ha="center", va="center", transform=ax.transAxes)

    elif chart == "Error Trend":
        ax.plot(st.session_state.hist_err, marker="o")

    st.pyplot(fig)

# ==================================================
# ADMIN ANALYTICS
# ==================================================
elif st.session_state.view == "Admin Analytics":
    st.title("🛡 Admin Analytics")

    ip = Counter(e["line_preview"].split()[0] for e in errors if e["line_preview"].split())
    if ip:
        st.dataframe(pd.DataFrame(ip.most_common(5), columns=["IP", "Errors"]), width="stretch")

# ==================================================
# DOWNLOAD REPORTS
# ==================================================
elif st.session_state.view == "Download Reports":
    st.title("📥 Download Reports")

    st.download_button("Summary CSV", pd.DataFrame([stats]).to_csv(index=False), "summary.csv")
    st.download_button("Errors CSV", pd.DataFrame(errors).to_csv(index=False), "errors.csv")
    st.download_button("Full JSON", json.dumps(result, indent=4), "analysis.json")

# ==================================================
# AUTO REFRESH
# ==================================================
st.caption(
    f"Active log: {os.path.basename(st.session_state.active_log_path)} | "
    f"Last updated: {summary['completion_time']} | Auto refresh every {REFRESH_SECONDS}s"
)

time.sleep(REFRESH_SECONDS)
st.rerun()

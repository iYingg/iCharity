import streamlit as st
import pandas as pd
import time
import requests
import plotly.graph_objects as go
from datetime import datetime
from io import BytesIO

# 尝试导入 qrcode [cite: 106-111]
try:
    import qrcode
    HAS_QR = True
except ImportError:
    HAS_QR = False

# ===========================
# 1. 核心配置 (适配前后端分离)
# ===========================
API_URL = "http://localhost:8000"  # Docker 内部通信可能需要调整为 http://backend:8000，本地调试用 localhost
CURRENCY = "C-CNY" 

# ===========================
# 2. 工具函数
# ===========================
def api_get(endpoint, params=None):
    try:
        r = requests.get(f"{API_URL}{endpoint}", params=params)
        return r.json() if r.status_code == 200 else {}
    except: return {}

def api_post(endpoint, json_data=None, files=None):
    try:
        if files:
            r = requests.post(f"{API_URL}{endpoint}", files=files)
        else:
            r = requests.post(f"{API_URL}{endpoint}", json=json_data)
        return r.json()
    except Exception as e: return {"error": str(e)}

def generate_qr(data): 
    if not HAS_QR: return None
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#004E92", back_color="white")
    buf = BytesIO()
    img.save(buf)
    return buf.getvalue()

# ===========================
# 3. 页面初始化 [cite: 202-224]
# ===========================
st.set_page_config(page_title="iCharity Pro", page_icon="💎", layout="wide")

# CSS 样式严格还原 [cite: 208-224]
st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%); }
.macos-card { background: rgba(255, 255, 255, 0.9); backdrop-filter: blur(10px); padding: 25px; border-radius: 16px; margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.05);
border: 1px solid rgba(255,255,255,0.6); transition: transform 0.3s ease, box-shadow 0.3s ease; }
.macos-card:hover { transform: translateY(-5px); box-shadow: 0 8px 25px rgba(0,78,146,0.15); }
.cert-container { background: radial-gradient(circle at center, #ffffff 0%, #f8f9fa 100%); border: 2px solid #D4AF37; border-radius: 12px; padding: 40px; text-align: center;
box-shadow: 0 10px 30px rgba(212, 175, 55, 0.2); }
.stButton>button { background: linear-gradient(90deg, #004e92 0%, #000428 100%); color: white; border-radius: 10px; height: 48px; border: none; font-weight: 600; letter-spacing: 1px;
}
.stProgress > div > div > div > div { background-image: linear-gradient(to right, #00c6ff, #0072ff); }
div[data-testid="stMetricValue"] { font-size: 28px; color: #004e92; font-weight: 700; }
.timeline-card { position: relative; background: white; border-radius: 8px; padding: 15px 20px; margin-left: 20px; margin-bottom: 20px; border-left: 4px solid #0072ff;
box-shadow: 0 2px 8px rgba(0,0,0,0.05); }
h1, h2, h3 { font-family: 'Helvetica Neue', sans-serif; color: #1a1a1a; }
</style>
""", unsafe_allow_html=True)

# Session 初始化 [cite: 205-207]
if 'logged_in' not in st.session_state: st.session_state.logged_in = False
if 'current_account' not in st.session_state: st.session_state.current_account = None
if 'user_role' not in st.session_state: st.session_state.user_role = None

# ===========================
# 4. 登录模块 [cite: 241-296]
# ===========================
if not st.session_state.logged_in:
    st.markdown("<br><br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.markdown('<div class="macos-card" style="text-align:center; padding:40px;">', unsafe_allow_html=True)
        st.image("https://img.icons8.com/fluency/240/charity.png", width=120)
        st.markdown("<h1 style='color:#004e92;'>iCharity 善行链</h1>", unsafe_allow_html=True)
        st.markdown(f"<p style='color:gray;'>基于 {CURRENCY} 通证的公益资金全链路追溯系统 V5.2</p>", unsafe_allow_html=True)
        st.markdown("---")
        
        # 获取系统信息替代原有的 Web3 连接检查
        sys_info = api_get("/system_info")
        if "error" in sys_info:
            st.error("🔴 无法连接后端 API，请检查 8000 端口服务")
        else:
            accounts = sys_info.get("accounts", [])
            owner = sys_info.get("owner")
            auditor = sys_info.get("auditor")
            
            tab1, tab2 = st.tabs(["🔑 用户登录", "📝 快速注册"])
            
            with tab1:
                sel = st.selectbox("账户", accounts, key='l_s')
                if sel == owner: r, n = "ADMIN", "💼 基金会管理员"
                elif sel == auditor: r, n = "AUDITOR", "⚖️ 独立审计员"
                else: r, n = "DONOR", "❤️ 爱心捐赠者"
                
                st.info(f"身份: {n}")
                pwd = st.text_input("密码", type="password", key='l_p')
                
                if st.button("🚀 登录"):
                    res = api_post("/login", {"address": sel, "password": pwd})
                    if res.get("status") == "success":
                        st.session_state.logged_in = True
                        st.session_state.current_account = sel
                        st.session_state.user_role = r
                        st.rerun()
                    else:
                        st.error(res.get("msg", "密码错误"))

            with tab2:
                # 简化注册逻辑，直接调用登录接口（假设后端处理自动注册或你需要补充注册接口）
                # 这里为了保留界面，复用逻辑
                st.info("Demo 环境：新用户首次登录自动注册")
                sel_r = st.selectbox("选择账户", accounts, key='r_s')
                p1 = st.text_input("设密", type="password", key='r_1')
                p2 = st.text_input("确认", type="password", key='r_2')
                
                if st.button("✨ 注册"):
                    if p1 == p2 and p1:
                        res = api_post("/login", {"address": sel_r, "password": p1})
                        if res.get("status") == "success":
                            st.session_state.logged_in = True
                            st.session_state.current_account = sel_r
                            st.session_state.user_role = "DONOR"
                            st.balloons(); st.rerun()
                    else:
                        st.error("密码不一致")

        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ===========================
# 5. 主系统 [cite: 298-325]
# ===========================
with st.sidebar:
    st.image("https://img.icons8.com/fluency/240/charity.png", width=60)
    st.markdown("### iCharity Pro")
    st.caption(f"User: {st.session_state.current_account[:6]}...")
    
    role = st.session_state.user_role
    if role == 'ADMIN':
        st.info("💼 基金会管理员")
        menu = st.radio("导航", ["📊 监管驾驶舱", "➕ 发布新项目", "🔍 全链路溯源", "💸 申请拨付", "📢 成果发布"])
    elif role == 'AUDITOR':
        st.warning("⚖️ 独立审计员")
        menu = st.radio("导航", ["📊 监管驾驶舱", "🔍 全链路溯源", "✅ 审批放款"])
    else:
        st.success("❤️ 爱心捐赠者")
        menu = st.radio("导航", ["📊 项目大厅", "🔍 全链路溯源", "❤️ 发起捐赠"])
        
    st.markdown("---")
    if st.button("🚪 退出"):
        st.session_state.logged_in = False
        st.rerun()

# 获取公共数据
dashboard = api_get("/dashboard")
projects_list = dashboard.get("projects", [])
requests_list = dashboard.get("requests", [])
# 构建 PROJECT_DATA 字典以适配原有逻辑
PROJECT_DATA = {p['name']: p['target'] for p in projects_list}

# --- 模块：监管/项目大厅 [cite: 338-400] ---
if menu in ["📊 监管驾驶舱", "📊 项目大厅"]:
    st.header(menu)
    if st.button("🔄 刷新"): st.rerun()
    
    # 指标卡片
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="macos-card" style="text-align:center; border-left:5px solid #00c6ff;">', unsafe_allow_html=True)
        st.metric(f"资金池余额", f"{dashboard.get('balance', 0):,.2f} {CURRENCY}")
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="macos-card" style="text-align:center; border-left:5px solid #0072ff;">', unsafe_allow_html=True)
        st.metric("累计捐赠笔数", dashboard.get('donation_count', 0))
        st.markdown('</div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="macos-card" style="text-align:center; border-left:5px solid #f093fb;">', unsafe_allow_html=True)
        st.metric("待审支出申请", dashboard.get('pending_count', 0))
        st.markdown('</div>', unsafe_allow_html=True)

    # 项目进度
    st.subheader("🚀 项目进度")
    cols = st.columns(2)
    for idx, p in enumerate(projects_list):
        with cols[idx % 2]:
            st.markdown(f'<div class="macos-card"><h4>{p["name"]}</h4>', unsafe_allow_html=True)
            st.write(f"已筹 ¥{p['raised']:,.0f} / ¥{p['target']:,.0f}")
            ratio = min(p['raised']/p['target'], 1.0) if p['target'] > 0 else 0
            st.progress(ratio)
            
            if HAS_QR and menu == "📊 项目大厅":
                with st.expander("📱 扫码监督"):
                    st.image(generate_qr(f"project:{p['name']}"), width=100)
            st.markdown('</div>', unsafe_allow_html=True)

    # 资金全链路流向 (Sankey Diagram)
    st.subheader(f"🌊 资金全链路流向")
    st.markdown('<div class="macos-card">', unsafe_allow_html=True)
    
    donations = api_get("/donations") # 获取捐赠列表
    if donations:
        donors = []
        amts = []
        projs = []
        for d in donations:
            donors.append("匿名" if d['is_anonymous'] else f"用户 {d['donor'][:4]}")
            amts.append(d['amount'])
            projs.append(d['project'])
            
        u_d = list(set(donors))
        u_p = [p['name'] for p in projects_list]
        
        src, tgt, val = [], [], []
        # Donor -> Pool
        for d, a in zip(donors, amts):
            if d in u_d:
                src.append(u_d.index(d))
                tgt.append(len(u_d)) # Pool index
                val.append(a)
        # Pool -> Project
        for p, a in zip(projs, amts):
            src.append(len(u_d))
            if p in u_p:
                tgt.append(len(u_d) + 1 + u_p.index(p))
                val.append(a)
                
        fig = go.Figure(data=[go.Sankey(
            node=dict(label=u_d + ["资金池"] + u_p, color="blue"),
            link=dict(source=src, target=tgt, value=val)
        )])
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无数据")
    st.markdown('</div>', unsafe_allow_html=True)

# --- 模块：发布新项目 [cite: 401-415] ---
elif menu == "➕ 发布新项目":
    st.header(f"➕ 项目立项发布")
    st.markdown('<div class="macos-card">', unsafe_allow_html=True)
    with st.form("new_proj"):
        n = st.text_input("项目名称")
        t = st.number_input(f"目标金额 ({CURRENCY})", 1000.0, step=1000.0)
        if st.form_submit_button("🔗 上链发布"):
            # 注意：需要在后端实现 /create_project 接口
            res = api_post("/create_project", {"sender": st.session_state.current_account, "name": n, "target": t})
            if "tx" in res:
                st.success(f"✅ 项目《{n}》已创建！")
                time.sleep(1); st.rerun()
            else:
                st.error(f"失败 (请确认后端已实现该接口): {res}")
    st.markdown('</div>', unsafe_allow_html=True)

# --- 模块：全链路溯源 [cite: 416-478] ---
elif menu == "🔍 全链路溯源":
    st.header("🔍 全链路追溯")
    if PROJECT_DATA:
        target_proj = st.selectbox("选择项目", list(PROJECT_DATA.keys()))
        try:
            # 获取所有事件数据
            events = []
            
            # 1. 捐赠
            donations = api_get("/donations")
            for d in donations:
                if d['project'] == target_proj:
                    events.append({
                        "time": d['timestamp'],
                        "type": "💰 收到捐赠",
                        "desc": f"+ {d['amount']} {CURRENCY}",
                        "detail": f"寄语: {d['message']}"
                    })
            
            # 2. 支出 (从 requests 获取)
            for r in requests_list:
                if r['project'] == target_proj and r['approved']:
                    events.append({
                        "time": datetime.now().timestamp(), # 简化：实际应记录审批时间
                        "type": "💸 资金拨付",
                        "desc": f"- {r['amount']} {CURRENCY}",
                        "detail": f"用途: {r['purpose']}",
                        "hash": r['proof_hash']
                    })

            # 3. 成果 (需要后端支持 /impacts 接口)
            impacts = api_get("/impacts") # 假设后端有此接口
            if isinstance(impacts, list):
                for imp in impacts:
                    if imp['project'] == target_proj:
                        events.append({
                            "time": imp['timestamp'],
                            "type": "📢 成果反馈",
                            "desc": imp['title'],
                            "detail": "已存证",
                            "hash": imp['image_hash']
                        })

            events.sort(key=lambda x: x['time'], reverse=True)
            
            if not events:
                st.info("该项目暂无动态")
                
            for e in events:
                t_str = datetime.fromtimestamp(e['time']).strftime('%Y-%m-%d %H:%M')
                st.markdown(f"""
                <div class="timeline-card">
                <small style="color:gray;">{t_str}</small><br>
                <b>{e['type']}</b> {e['desc']}<br>
                <span style="font-size:0.9em; color:#555;">{e['detail']}</span>
                </div>
                """, unsafe_allow_html=True)
                
                # 图片展示逻辑 
                if 'hash' in e and e['hash']:
                    # 使用后端 API 图片路径
                    img_url = f"{API_URL}/images/{e['hash']}.png"
                    st.image(img_url, caption="📸 链上存证影像", width=250)
                    
        except Exception as e: st.error(str(e))
    else: st.warning("无项目")

# --- 模块：发起捐赠 [cite: 480-503] ---
elif menu == "❤️ 发起捐赠":
    st.header("❤️ 发起定向捐赠")
    c1, c2 = st.columns([1,1])
    with c1:
        st.markdown('<div class="macos-card">', unsafe_allow_html=True)
        with st.form("don"):
            st.info(f"账户: {st.session_state.current_account}")
            if PROJECT_DATA:
                p = st.selectbox("选择项目", list(PROJECT_DATA.keys()))
                a = st.number_input(f"金额 ({CURRENCY})", 0.1, step=1.0)
                m = st.text_input("寄语", "加油")
                anon = st.checkbox("🕶️ 匿名", False)
                
                if st.form_submit_button("🚀 捐赠"):
                    payload = {
                        "sender": st.session_state.current_account,
                        "project_name": p,
                        "amount": a,
                        "message": m,
                        "anonymous": anon
                    }
                    res = api_post("/donate", payload)
                    if "tx" in res:
                        st.success("成功")
                        st.session_state.ld={"p":p,"a":a,"u":"匿名" if anon else st.session_state.current_account}
                        time.sleep(1); st.rerun()
                    else:
                        st.error(f"失败: {res}")
            else: st.warning("无项目")
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        if 'ld' in st.session_state:
            st.balloons()

# --- 模块：资金审批 [cite: 505-522] ---
elif menu == "💸 申请拨付":
    st.header("💸 发起资金支出申请")
    st.markdown('<div class="macos-card">', unsafe_allow_html=True)
    
    # 调整：文件上传必须在 Form 外部 (Streamlit 限制)
    f = st.file_uploader("上传凭证 (模拟存证)")
    
    with st.form("req"):
        if PROJECT_DATA:
            proj_select = st.selectbox("关联项目", list(PROJECT_DATA.keys()))
            pur = st.text_input("资金用途")
            amt = st.number_input(f"申请金额 ({CURRENCY})", 0.1)
            
            submit = st.form_submit_button("📤 提交至审计员")
            
            if submit:
                if f:
                    # 1. 上传图片
                    files = {"file": f.getvalue()}
                    up_res = requests.post(f"{API_URL}/upload_proof", files=files).json()
                    
                    if "hash" in up_res:
                        # 2. 提交申请
                        payload = {
                            "sender": st.session_state.current_account,
                            "amount": amt,
                            "purpose": pur,
                            "project_name": proj_select,
                            "proof_hash": up_res['hash']
                        }
                        res = api_post("/request_spend", payload)
                        if "tx" in res:
                            st.success("申请已提交！"); time.sleep(1); st.rerun()
                        else:
                            st.error(f"申请失败: {res}")
                    else:
                        st.error("图片上传失败")
                else: st.error("请上传凭证")
        else: st.warning("无项目")
    st.markdown('</div>', unsafe_allow_html=True)

# --- 模块：审批放款 [cite: 523-543] ---
elif menu == "✅ 审批放款":
    st.header("✅ 审计与放款")
    has_pending = False
    
    # 使用从 API 获取的 requests_list
    for r in requests_list:
        if not r['approved']:
            has_pending = True
            with st.expander(f"🔴 待审申请 #{r['id']}: {r['purpose']} ({r['amount']} {CURRENCY})"):
                c1, c2 = st.columns([1, 1])
                with c1:
                    st.write(f" 申请人:  {r['applicant']}")
                    st.write(f" 项目:  {r['project']}")
                    st.code(f"Hash: {r['proof_hash']}")
                    # 图片展示
                    if r['proof_hash']:
                        st.image(f"{API_URL}/images/{r['proof_hash']}.png", caption="凭证", width=300)
                with c2:
                    if st.button("⚖️ 批准放款", key=f"b{r['id']}"):
                        res = api_get(f"/approve_spend/{r['id']}?auditor_addr={st.session_state.current_account}")
                        if "tx" in res:
                            st.success("已批准！"); time.sleep(1); st.rerun()
                        else:
                            st.error(str(res))

    if not has_pending: st.info("当前无待审批的申请。")

# --- 模块：成果发布 [cite: 545-557] ---
elif menu == "📢 成果发布":
    st.header("📢 发布成果")
    # 文件上传移出 Form
    f = st.file_uploader("照片")
    
    with st.form("imp"):
        if PROJECT_DATA:
            p = st.selectbox("项目", list(PROJECT_DATA.keys()))
            t = st.text_input("标题")
            
            if st.form_submit_button("发布"):
                if f:
                    # 1. 上传图片
                    files = {"file": f.getvalue()}
                    up_res = requests.post(f"{API_URL}/upload_proof", files=files).json()
                    
                    if "hash" in up_res:
                        # 2. 调用发布接口 (需后端支持 /publish_impact)
                        payload = {
                            "sender": st.session_state.current_account,
                            "project": p,
                            "title": t,
                            "image_hash": up_res['hash']
                        }
                        res = api_post("/publish_impact", payload)
                        if "tx" in res:
                            st.success("成功"); st.rerun()
                        else:
                            st.error(f"失败: {res}")
                else: st.error("请上传照片")
    st.markdown('</div>', unsafe_allow_html=True)
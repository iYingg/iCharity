from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import services
import json

app = FastAPI()

# 挂载静态文件目录，让前端可以通过 URL 访问图片
app.mount("/images", StaticFiles(directory="proof_images"), name="images")

# 数据模型
class LoginReq(BaseModel):
    address: str
    password: str

class DonateReq(BaseModel):
    sender: str
    project_name: str
    amount: float
    message: str
    anonymous: bool

class SpendReq(BaseModel):
    sender: str # 申请人
    amount: float
    purpose: str
    project_name: str
    proof_hash: str

# === 接口 ===

@app.get("/system_info")
def system_info():
    """获取系统基础信息：账户列表、角色"""
    if not services.contract: return {"error": "Contract not connected"}
    
    owner = services.contract.functions.owner().call()
    auditor = services.contract.functions.auditor().call()
    accounts = services.get_all_accounts()
    
    return {
        "owner": owner,
        "auditor": auditor,
        "accounts": accounts
    }

@app.post("/login")
def login(req: LoginReq):
    db = services.get_users_db()
    # 简单模拟：如果该地址在库里且密码对，或者库里没有该地址(注册逻辑简化)，都允许
    # 严格模式下应该分开 注册/登录，这里为了保留原Demo体验
    if req.address in db:
        if db[req.address] == req.password:
            return {"status": "success"}
        else:
            return {"status": "fail", "msg": "密码错误"}
    else:
        # 自动注册
        db[req.address] = req.password
        services.save_users_db(db)
        return {"status": "success", "msg": "新用户注册成功"}

@app.get("/dashboard")
def dashboard():
    """获取驾驶舱数据"""
    c = services.contract
    w3 = services.w3
    
    # 基础统计
    bal = w3.from_wei(w3.eth.get_balance(c.address), 'ether')
    don_cnt = c.functions.getDonationCount().call()
    req_cnt = c.functions.getRequestCount().call()
    
    # 计算待审数量
    pending = 0
    requests_data = []
    for i in range(req_cnt):
        r = c.functions.requests(i).call()
        # r结构: [id, amount, purpose, proofHash, applicant, projectName, executed, approved]
        if not r[7]: pending += 1 # approved == False
        
        requests_data.append({
            "id": r[0],
            "amount": float(w3.from_wei(r[1], 'ether')),
            "purpose": r[2],
            "proof_hash": r[3],
            "applicant": r[4],
            "project": r[5],
            "executed": r[6],
            "approved": r[7]
        })

    # 项目进度
    proj_cnt = c.functions.getProjectCount().call()
    projects = []
    for i in range(proj_cnt):
        name = c.functions.getProjectName(i).call()
        det = c.functions.getProjectDetails(name).call()
        projects.append({
            "name": name,
            "target": float(w3.from_wei(det[0], 'ether')),
            "raised": float(w3.from_wei(det[1], 'ether'))
        })
        
    return {
        "balance": float(bal),
        "donation_count": don_cnt,
        "pending_count": pending,
        "projects": projects,
        "requests": requests_data
    }

@app.get("/donations")
def get_donations():
    """获取所有捐赠记录（用于溯源图表）"""
    c = services.contract
    cnt = c.functions.getDonationCount().call()
    data = []
    for i in range(cnt):
        d = c.functions.donations(i).call()
        # d结构: [donor, amount, project, message, time, isAnonymous]
        data.append({
            "donor": d[0],
            "amount": float(services.w3.from_wei(d[1], 'ether')),
            "project": d[2],
            "message": d[3],
            "timestamp": d[4],
            "is_anonymous": d[5]
        })
    return data

@app.post("/donate")
def make_donation(req: DonateReq):
    """发起捐赠"""
    tx_hash = services.contract.functions.donate(
        req.project_name, req.message, req.anonymous
    ).transact({
        'from': req.sender,
        'value': services.w3.to_wei(req.amount, 'ether')
    })
    return {"tx": tx_hash.hex()}

@app.post("/upload_proof")
async def upload_proof(file: UploadFile = File(...)):
    """上传凭证图片"""
    content = await file.read()
    file_hash = services.save_image(content)
    return {"hash": file_hash, "url": f"/images/{file_hash}.png"}

@app.post("/request_spend")
def request_spend(req: SpendReq):
    """管理员申请资金"""
    wei_amt = services.w3.to_wei(req.amount, 'ether')
    tx = services.contract.functions.requestSpend(
        wei_amt, req.purpose, req.proof_hash, req.project_name
    ).transact({'from': req.sender})
    return {"tx": tx.hex()}

@app.get("/approve_spend/{req_id}")
def approve_spend(req_id: int, auditor_addr: str):
    """审计员批准资金"""
    tx = services.contract.functions.approveSpend(req_id).transact({'from': auditor_addr})
    return {"tx": tx.hex()}
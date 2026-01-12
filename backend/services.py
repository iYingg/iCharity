import json
import os
import hashlib
from web3 import Web3

# === 配置 ===
GANACHE_URL = "http://127.0.0.1:8545"  # 你的 Ganache 端口
ARTIFACT_PATH = "../truffle/build/contracts/CharityTrace.json" # Truffle 编译结果
IMG_DIR = "proof_images"
USER_DB = "users.json"

# 确保图片目录存在
if not os.path.exists(IMG_DIR):
    os.makedirs(IMG_DIR)

# 连接区块链
w3 = Web3(Web3.HTTPProvider(GANACHE_URL))

def get_contract():
    """读取 Truffle artifact 并初始化合约对象"""
    if not os.path.exists(ARTIFACT_PATH):
        raise Exception("找不到合约文件，请先运行 truffle migrate")
        
    with open(ARTIFACT_PATH) as f:
        artifact = json.load(f)
    
    # 自动获取最新网络的合约地址
    net_id = str(w3.eth.chain_id)
    networks = artifact.get('networks', {})
    
    # 尝试匹配网络ID，如果匹配不到则取最后一个部署记录
    if net_id in networks:
        address = networks[net_id]['address']
    elif len(networks) > 0:
        address = networks[list(networks.keys())[-1]]['address']
    else:
        raise Exception("合约未部署到当前网络")

    return w3.eth.contract(address=address, abi=artifact['abi'])

# 初始化合约实例
try:
    contract = get_contract()
    print(f"Connected to contract at {contract.address}")
except Exception as e:
    contract = None
    print(f"Warning: Contract connection failed - {e}")

# === 用户管理 (模拟数据库) ===
def get_users_db():
    if not os.path.exists(USER_DB): return {}
    with open(USER_DB, 'r') as f: return json.load(f)

def save_users_db(data):
    with open(USER_DB, 'w') as f: json.dump(data, f)

def init_default_users():
    """初始化默认管理员和审计员密码"""
    if not contract: return
    try:
        owner = contract.functions.owner().call()
        auditor = contract.functions.auditor().call()
        db = get_users_db()
        
        updated = False
        if owner not in db:
            db[owner] = "admin888" # 默认管理员密码
            updated = True
        if auditor not in db:
            db[auditor] = "audit888" # 默认审计员密码
            updated = True
            
        if updated: save_users_db(db)
    except:
        pass

# 初始化一次用户
init_default_users()

# === 辅助功能 ===
def save_image(file_bytes):
    """保存图片并返回 Hash"""
    file_hash = "0x" + hashlib.sha256(file_bytes).hexdigest()
    path = os.path.join(IMG_DIR, f"{file_hash}.png")
    with open(path, "wb") as f:
        f.write(file_bytes)
    return file_hash

def get_all_accounts():
    return w3.eth.accounts
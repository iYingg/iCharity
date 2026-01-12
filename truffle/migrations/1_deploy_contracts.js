const CharityTrace = artifacts.require("CharityTrace");

module.exports = function (deployer, network, accounts) {
  // accounts 数组是 Ganache 生成的账户列表
  // accounts[0] 默认是合约部署者 (Owner/Admin)
  // 我们指定 accounts[1] 为审计员 (Auditor)
  
  const auditorAccount = accounts[1];

  // 部署合约，传入审计员地址作为构造函数参数
  deployer.deploy(CharityTrace, auditorAccount);
};
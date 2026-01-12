module.exports = {
  networks: {
    development: {
      host: "127.0.0.1",     // 本地回环地址
      port: 8545,            // ⚠️ 请确认这里与你启动 ganache 的端口一致 (命令行版默认8545)
      network_id: "*",       // 匹配任何网络 ID
    },
  },

  // 配置编译器版本与合约一致
  compilers: {
    solc: {
      version: "0.8.0",      // 对应 pragma solidity ^0.8.0
    }
  }
};
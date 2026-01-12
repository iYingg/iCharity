// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract CharityTrace {
    uint256 constant C_CNY = 10 ** 18; // 定义单位

    event NewDonation(address indexed donor, uint256 amount, string project, string message, uint256 timestamp);
    event SpendRequested(uint256 indexed id, string purpose, uint256 amount, address applicant, string projectName);
    event SpendApproved(uint256 indexed id, address auditor, uint256 timestamp);
    event ProjectImpact(address indexed admin, string project, string title, string imageHash, uint256 timestamp);
    event ProjectCreated(string name, uint256 targetAmount, uint256 timestamp);

    address public owner;
    address public auditor;

    struct Project {
        string name;
        uint256 targetAmount;
        uint256 raisedAmount;
        bool exists;
    }

    struct Donation {
        address donor;
        uint256 amount;
        string project;
        string message;
        uint256 timestamp;
        bool isAnonymous;
    }

    struct SpendRequest {
        uint256 id;
        uint256 amount;
        string purpose;
        string proofHash;
        address applicant;
        string projectName;
        bool executed;
        bool approved;
    }

    struct Impact {
        string project;
        string title;
        string imageHash;
        uint256 timestamp;
    }

    string[] public projectList;
    mapping(string => Project) public projects;
    Donation[] public donations;
    SpendRequest[] public requests;
    Impact[] public impacts;

    // 构造函数：初始化时需要指定审计员地址
    constructor(address _auditor) {
        owner = msg.sender;
        auditor = _auditor;
        // 初始化一些测试项目
        _createProject(unicode"乡村图书馆建设", 500000 * C_CNY);
        _createProject(unicode"突发灾害紧急救援", 1000000 * C_CNY);
    }

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier onlyAuditor() {
        require(msg.sender == auditor, "Only auditor");
        _;
    }

    function _createProject(string memory _name, uint256 _target) internal {
        if (!projects[_name].exists) {
            projects[_name] = Project(_name, _target, 0, true);
            projectList.push(_name);
            emit ProjectCreated(_name, _target, block.timestamp);
        }
    }

    function createProject(string memory _name, uint256 _target) public onlyOwner {
        require(!projects[_name].exists, "Exists");
        _createProject(_name, _target);
    }

    function donate(string memory _project, string memory _message, bool _isAnonymous) public payable {
        require(msg.value > 0, "Amount > 0");
        require(projects[_project].exists, "No project");
        donations.push(Donation(msg.sender, msg.value, _project, _message, block.timestamp, _isAnonymous));
        projects[_project].raisedAmount += msg.value;
        emit NewDonation(msg.sender, msg.value, _project, _message, block.timestamp);
    }

    function requestSpend(uint256 _amount, string memory _purpose, string memory _proofHash, string memory _projectName) public onlyOwner {
        require(address(this).balance >= _amount, "Insufficient fund");
        requests.push(SpendRequest(requests.length, _amount, _purpose, _proofHash, msg.sender, _projectName, false, false));
        emit SpendRequested(requests.length - 1, _purpose, _amount, msg.sender, _projectName);
    }

    function approveSpend(uint256 _id) public onlyAuditor {
        SpendRequest storage req = requests[_id];
        require(!req.executed, "Executed");
        require(!req.approved, "Approved");
        require(address(this).balance >= req.amount, "Insufficient fund");
        
        req.approved = true;
        req.executed = true;
        payable(req.applicant).transfer(req.amount);
        
        emit SpendApproved(_id, msg.sender, block.timestamp);
    }

    function publishImpact(string memory _project, string memory _title, string memory _imageHash) public onlyOwner {
        impacts.push(Impact(_project, _title, _imageHash, block.timestamp));
        emit ProjectImpact(msg.sender, _project, _title, _imageHash, block.timestamp);
    }

    // Getters
    function getProjectCount() public view returns (uint256) { return projectList.length; }
    function getProjectName(uint256 index) public view returns (string memory) { return projectList[index]; }
    function getProjectDetails(string memory _name) public view returns (uint256, uint256) {
        return (projects[_name].targetAmount, projects[_name].raisedAmount);
    }
    function getDonationCount() public view returns (uint256) { return donations.length; }
    function getRequestCount() public view returns (uint256) { return requests.length; }
    function getImpactCount() public view returns (uint256) { return impacts.length; }
}
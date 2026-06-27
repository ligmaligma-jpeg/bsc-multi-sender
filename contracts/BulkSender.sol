// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title BulkSender
 * @notice Send BNB or tokens to multiple addresses in one transaction
 * @dev Dev fee: 0.5% hardcoded on BNB sends
 *      Dev address: 0x6A3404e7fdeE519AaaB364E1C27Db07aa99Ec922
 */

interface IERC20 {
    function transfer(address recipient, uint256 amount) external returns (bool);
    function transferFrom(address sender, address recipient, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
    function allowance(address owner, address spender) external view returns (uint256);
}

contract BulkSender {
    address public owner;
    address public devAddress;
    
    uint256 public constant DEV_FEE_BPS = 50; // 0.5%
    uint256 public constant MAX_BPS = 10000;
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }
    
    constructor(address _devAddress) {
        owner = msg.sender;
        devAddress = _devAddress;
    }
    
    receive() external payable {}
    
    /**
     * @notice Send BNB to multiple addresses
     * @param recipients Array of addresses
     * @param amounts Array of amounts (in wei)
     * 
     * Total BNB sent = sum(amounts) + dev fee (0.5%)
     * Total to send = sum(amounts) * 10050 / 10000
     */
    function multiSendBNB(
        address[] calldata recipients,
        uint256[] calldata amounts
    ) external payable {
        require(recipients.length == amounts.length, "Length mismatch");
        require(recipients.length > 0, "Empty arrays");
        require(recipients.length <= 500, "Max 500 recipients");
        
        uint256 totalToSend = 0;
        for (uint256 i = 0; i < amounts.length; i++) {
            require(amounts[i] > 0, "Zero amount");
            totalToSend += amounts[i];
        }
        
        // Calculate dev fee: 0.5% of total
        uint256 devFee = (totalToSend * DEV_FEE_BPS) / MAX_BPS;
        uint256 requiredBalance = totalToSend + devFee;
        
        require(msg.value >= requiredBalance, "Insufficient BNB");
        
        // Send dev fee first
        if (devFee > 0) {
            (bool sent, ) = devAddress.call{value: devFee}("");
            require(sent, "Dev fee failed");
        }
        
        // Send to recipients
        for (uint256 i = 0; i < recipients.length; i++) {
            (bool sent, ) = recipients[i].call{value: amounts[i]}("");
            require(sent, "Transfer failed");
        }
        
        // Refund excess
        uint256 excess = msg.value - requiredBalance;
        if (excess > 0) {
            (bool sent, ) = msg.sender.call{value: excess}("");
            require(sent, "Refund failed");
        }
    }
    
    /**
     * @notice Send tokens to multiple addresses
     * @param token Token contract address
     * @param recipients Array of addresses
     * @param amounts Array of amounts
     */
    function multiSendToken(
        address token,
        address[] calldata recipients,
        uint256[] calldata amounts
    ) external {
        require(recipients.length == amounts.length, "Length mismatch");
        require(recipients.length > 0, "Empty arrays");
        require(recipients.length <= 500, "Max 500 recipients");
        
        uint256 totalToSend = 0;
        for (uint256 i = 0; i < amounts.length; i++) {
            require(amounts[i] > 0, "Zero amount");
            totalToSend += amounts[i];
        }
        
        // Dev fee in tokens (0.5%)
        uint256 devFee = (totalToSend * DEV_FEE_BPS) / MAX_BPS;
        uint256 totalNeeded = totalToSend + devFee;
        
        require(
            IERC20(token).transferFrom(msg.sender, address(this), totalNeeded),
            "TransferFrom failed"
        );
        
        // Send dev fee
        if (devFee > 0) {
            require(IERC20(token).transfer(devAddress, devFee), "Dev fee failed");
        }
        
        // Send to recipients
        for (uint256 i = 0; i < recipients.length; i++) {
            require(IERC20(token).transfer(recipients[i], amounts[i]), "Transfer failed");
        }
    }
    
    function withdrawTokens(address token) external onlyOwner {
        uint256 balance = IERC20(token).balanceOf(address(this));
        if (balance > 0) {
            IERC20(token).transfer(owner, balance);
        }
    }
    
    function withdrawBNB() external onlyOwner {
        (bool sent, ) = owner.call{value: address(this).balance}("");
        require(sent, "Withdraw failed");
    }
    
    // Admin: update dev address if needed
    function updateDevAddress(address _devAddress) external onlyOwner {
        devAddress = _devAddress;
    }
}

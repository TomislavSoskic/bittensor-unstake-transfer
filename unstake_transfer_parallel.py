#!/usr/bin/env python3

import asyncio
import sys
import getpass
from concurrent.futures import ThreadPoolExecutor, as_completed
import bittensor as bt
import bittensor.utils.balance as btbalance

def unstake_transfer_wallet(coldkey_name: str, netuid: int, destination: str, password: str):
    """Unstake all hotkeys and transfer funds for a given coldkey"""
    try:
        print(f"🚀 Starting unstake_transfer for {coldkey_name}...")
        
        # Monkey-patch getpass to return our password
        import getpass as gp
        original_getpass = gp.getpass
        gp.getpass = lambda prompt="": password
        
        subtensor = bt.Subtensor(network="finney")
        min_stake = btbalance.Balance.from_tao(0.1, netuid=netuid)
        
        # Create wallet
        wallet = bt.Wallet(name=coldkey_name)
        
        # Unlock coldkey - getpass is now patched
        wallet.unlock_coldkey()
        
        # Restore original getpass
        gp.getpass = original_getpass
        
        print(f"🔓 Unlocked {coldkey_name}: {wallet.coldkeypub.ss58_address}")
        
        # Get all staked hotkeys for this netuid
        staked_hotkeylist = []
        staked_uidlist = []
        
        stakeinfo_list = subtensor.get_stake_info_for_coldkey(wallet.coldkeypub.ss58_address)
        for stakeinfo in stakeinfo_list:
            if stakeinfo.netuid == netuid and stakeinfo.stake > min_stake: 
                staked_hotkeylist.append(stakeinfo.hotkey_ss58)
                staked_uidlist.append(stakeinfo.netuid)
        
        # Unstake if there are any staked hotkeys
        if staked_hotkeylist:
            print(f"📋 {coldkey_name}: Unstaking {len(staked_hotkeylist)} hotkeys...")
            subtensor.unstake_multiple(wallet, staked_uidlist, staked_hotkeylist, unstake_all=True)
            print(f"✅ {coldkey_name}: Unstaking completed!")
        else:
            print(f"⚠️  {coldkey_name}: No hotkeys with stake > {min_stake} found on netuid {netuid}")
        
        # Get balance and transfer
        balance = subtensor.get_balance(wallet.coldkey.ss58_address)
        
        if balance < btbalance.Balance(0.0015):  # Need at least fee amount
            msg = f"Insufficient balance: {balance.tao} TAO (need at least 0.0015 for fee)"
            print(f"⚠️  {coldkey_name}: {msg}")
            return (coldkey_name, True, msg)
        
        transfer_amount = balance - btbalance.Balance(0.0015)
        print(f"💸 {coldkey_name}: Transferring {transfer_amount.tao} TAO to {destination[:8]}...")
        
        success = subtensor.transfer(
            wallet=wallet,
            dest=destination,
            amount=transfer_amount,
            wait_for_inclusion=True,
            wait_for_finalization=False
        )
        
        if success:
            print(f"✅ {coldkey_name}: Successfully transferred {transfer_amount.tao} TAO!")
            return (coldkey_name, True, f"Transferred {transfer_amount.tao} TAO")
        else:
            msg = "Transfer failed"
            print(f"❌ {coldkey_name}: {msg}")
            return (coldkey_name, False, msg)
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ {coldkey_name}: Failed - {error_msg}")
        return (coldkey_name, False, error_msg)


def main():
    print("=" * 50)
    print("Parallel Unstake & Transfer Script")
    print("=" * 50)
    print()
    
    # Configuration
    COLDKEYS = ["010-002", "79-001", "79-002", "79-003", "79-004"]
    # COLDKEYS = [
    #     "010-001", "010-002", "79-001", "79-002",
    #     "79-003", "79-004", "47-001", "102-001"
    # ]
    NETUID = 79
    DESTINATION = "5HBoT9yy6F2F9hH5qbdmgh6t4HBubBsJu8dmfQ9N2yud6UZk"
    # 5DM14HbPVnMkgJfq6SfDGrqZQxjdcJoASh3KGuauhsCMwAmh
    
    print(f"Netuid: {NETUID}")
    print(f"Destination: {DESTINATION}")
    print(f"Coldkeys: {len(COLDKEYS)}")
    print()
    
    # Get password once
    password = getpass.getpass("Enter coldkey password: ")
    print()
    print(f"Starting unstake & transfer for {len(COLDKEYS)} coldkeys...")
    print()
    
    # Use ThreadPoolExecutor for parallel execution
    results = []
    with ThreadPoolExecutor(max_workers=len(COLDKEYS)) as executor:
        # Submit all tasks
        future_to_coldkey = {
            executor.submit(unstake_transfer_wallet, coldkey, NETUID, DESTINATION, password): coldkey 
            for coldkey in COLDKEYS
        }
        
        # Wait for completion and collect results
        for future in as_completed(future_to_coldkey):
            coldkey = future_to_coldkey[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                print(f"❌ {coldkey}: Unexpected error - {e}")
                results.append((coldkey, False, str(e)))
    
    # Print summary
    print()
    print("=" * 50)
    print("Summary:")
    print("=" * 50)
    
    success_count = sum(1 for _, success, _ in results if success)
    failed_count = len(results) - success_count
    
    print(f"Total: {len(COLDKEYS)}")
    print(f"Success: {success_count}")
    print(f"Failed: {failed_count}")
    
    if failed_count > 0:
        print()
        print("Failed coldkeys:")
        for coldkey, success, msg in results:
            if not success:
                print(f"  ❌ {coldkey}: {msg}")
    
    if success_count > 0:
        print()
        print("Successful transfers:")
        for coldkey, success, msg in results:
            if success:
                print(f"  ✅ {coldkey}: {msg}")
    
    print("=" * 50)


if __name__ == "__main__":
    main()


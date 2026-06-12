#!/usr/bin/env python3

import asyncio
import sys
import getpass
from concurrent.futures import ThreadPoolExecutor, as_completed
import bittensor as bt
import bittensor.utils.balance as btbalance

def unstake_wallet(coldkey_name: str, netuid: int, password: str):
    """Unstake all hotkeys for a given coldkey"""
    try:
        print(f"🚀 Starting unstake for {coldkey_name}...")
        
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
        
        if not staked_hotkeylist:
            print(f"⚠️  {coldkey_name}: No hotkeys with stake > {min_stake} found on netuid {netuid}")
            return (coldkey_name, True, "No stakes to unstake")
        
        print(f"📋 {coldkey_name}: Found {len(staked_hotkeylist)} hotkeys to unstake")
        
        # Unstake all
        subtensor.unstake_multiple(wallet, staked_uidlist, staked_hotkeylist, unstake_all=True)
        
        print(f"✅ {coldkey_name}: Successfully unstaked!")
        return (coldkey_name, True, "Success")
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ {coldkey_name}: Failed - {error_msg}")
        return (coldkey_name, False, error_msg)


def main():
    print("=" * 50)
    print("Parallel Unstake Script")
    print("=" * 50)
    print()
    
    # Configuration
    COLDKEYS = [
        "010-001", "010-002", "79-001", "79-002",
        "79-003", "79-004", "47-001", "102-001"
    ]
    NETUID = 79
    
    # Get password once
    password = getpass.getpass("Enter coldkey password: ")
    print()
    print(f"Starting unstake for {len(COLDKEYS)} coldkeys...")
    print()
    
    # Use ThreadPoolExecutor for parallel execution
    results = []
    with ThreadPoolExecutor(max_workers=len(COLDKEYS)) as executor:
        # Submit all tasks
        future_to_coldkey = {
            executor.submit(unstake_wallet, coldkey, NETUID, password): coldkey 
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
    
    print("=" * 50)


if __name__ == "__main__":
    main()



import argparse
import os, sys, asyncio
import bittensor as bt
import bittensor.utils as btutils
import bittensor.utils.balance as btbalance
import time
import threading
from typing import List

from dotenv import load_dotenv
load_dotenv()

# ENVIRONMENT
print( bt.__version__ )
# print( os.environ.get("COLD_KEY") )
# print( os.environ.get('HOT_KEY') )
# print( os.environ.get('NET_ID') )

# cold_key = os.environ.get("COLD_KEY")
# hot_key = os.environ.get("HOT_KEY")
# net_id = int(os.environ.get('NET_ID'))

# WALLET
wallet_map = {} # dict => str, bt.Wallet
wallet_state_map = {}
threads = []

def initWallet(coldkey_name: str, hotkey_prefix: str, wallet_indexs: list[int]) :
    for idx, wallet_id in enumerate(wallet_indexs):
        hotkey_name = f"{hotkey_prefix}{wallet_id}"

        print(f"idx: {hotkey_name}")
        wallet = bt.Wallet(name=coldkey_name, hotkey=hotkey_name)

        bfind = False
        while not bfind:

            try:
                wallet.unlock_coldkey()
                print(f"unlock success --- {hotkey_name}")
                
                wallet_map[hotkey_name] = wallet
                wallet_state_map[hotkey_name] = False

            except Exception as e:
                print("unlock coldkey -- error")
                continue
            finally:
                pass

            bfind = hotkey_name in wallet_map.keys()

    print("unlock all success!")

def register_all():
    for key, value in wallet_map.items():

        thread = threading.Thread(target=register_subnet, args=(key, value))
        thread.start()
        threads.append(thread)

def register_subnet(hotkey_name: str, wallet: bt.Wallet, netuid: int=70) :

    print(f"register start-----------: {hotkey_name}, {netuid} ")
    subnet = bt.Subtensor(network="finney")
    prev_state = False

    while True:
        registered = subnet.register(wallet=wallet, netuid=netuid)
        if prev_state != registered:
            
            prev_state = registered
            wallet_state_map[hotkey_name] = registered

            state = "ok" if registered else "fail"
            print(f"register {state} -----------{hotkey_name}")

        print(f"try -- {hotkey_name}")
        time.sleep(1 if registered else 0.01)

def start_log():
    print("LOGSTART-------------------------------")

    while True:
        log_state = ""
        for key, value in wallet_state_map.items():
            log_state += f" {key[7:]} - {value}, "

        print("\n\n\nSTATE----------------------------------")
        print(f"{log_state}")
        print("\n\n\nSTATE----------------------------------")

        time.sleep(10)


# hotkeys = subtensor.get_hotkeys(wallet)
# print(btutils.get_hotkey_wallets_for_wallet(wallet))
# hotkeys = subtensor.get_hotkeys_for_coldkey(cold_key)
# print(hotkeys)

# subtensor.unstake_multiple(wallet, )

def unstake(coldkey_name: str, netuid: int, amount: float = None):
    subtensor = bt.Subtensor(network="finney")

    min_stake = btbalance.Balance.from_tao(0.1, netuid=netuid)
    print(f"🔑 wallet coldkey name: {coldkey_name} ")

    wallet = bt.Wallet(name=coldkey_name)
    wallet.unlock_coldkey()

    print(f"🔑 wallet coldkey : {wallet.coldkeypub.ss58_address} ")

    stakeinfo_list = subtensor.get_stake_info_for_coldkey(wallet.coldkeypub.ss58_address)

    # Default behaviour: unstake everything above the min threshold.
    if amount is None:
        staked_hotkeylist = []
        staked_uidlist = []

        for stakeinfo in stakeinfo_list:
            if stakeinfo.netuid == netuid and stakeinfo.stake > min_stake:
                staked_hotkeylist.append(stakeinfo.hotkey_ss58)
                staked_uidlist.append(stakeinfo.netuid)

        print(f"List : {staked_hotkeylist}")

        subtensor.unstake_multiple(wallet, staked_uidlist, staked_hotkeylist, unstake_all=True)
        return

    # Amount mode: unstake `amount` alpha per hotkey, with slippage protection.
    unstake_amount = btbalance.Balance.from_tao(amount, netuid=netuid)
    for stakeinfo in stakeinfo_list:
        if stakeinfo.netuid != netuid or stakeinfo.stake.rao == 0:
            continue
        if stakeinfo.stake < unstake_amount:
            print(f"⚠️  {stakeinfo.hotkey_ss58}: stake {stakeinfo.stake} < {unstake_amount}, skipping")
            continue

        print(f"📋 {stakeinfo.hotkey_ss58}: unstaking {unstake_amount} ...")
        response = subtensor.unstake(
            wallet=wallet,
            netuid=netuid,
            hotkey_ss58=stakeinfo.hotkey_ss58,
            amount=unstake_amount,
            safe_unstaking=True,      # abort if the rate moves beyond tolerance
            rate_tolerance=0.005,     # 0.5%
        )

        if response.success:
            print(f"✅ {stakeinfo.hotkey_ss58}: unstaked")
        else:
            print(f"❌ {stakeinfo.hotkey_ss58}: failed - {response.message}")

async def transfer(coldkey_name: str, destination: str):
    subtensor = bt.Subtensor(network="finney")

    print(f"🔑 wallet coldkey name: {coldkey_name} ")

    wallet = bt.Wallet(name=coldkey_name)
    wallet.unlock_coldkey()

    min_balance = subtensor.get_balance(wallet.coldkey.ss58_address)
    if min_balance < btbalance.Balance(0.0015): # fee
        print(f"TAO Amount failed: {min_balance}")
        return

    min_balance = min_balance - btbalance.Balance(0.0015)
    print(f"🔑 wallet coldkey : {wallet.coldkeypub.ss58_address}, {min_balance} ")

    success = subtensor.transfer(
        wallet=wallet,
        dest=destination,
        amount=min_balance,
        wait_for_inclusion=True, # Recommended to wait for inclusion
        wait_for_finalization=False # Can set to True for higher certainty
    )

    if success:
        print(f"Successfully transferred {min_balance.tao} TAO to {destination}")
    else:
        print("TAO transfer failed.")


async def unstake_transfer(coldkey_name: str, netuid: int, destination: str):
    subtensor = bt.Subtensor(network="finney")

    min_stake = btbalance.Balance.from_tao(0.1, netuid=netuid)
    print(f"🔑 wallet coldkey name: {coldkey_name} ")

    wallet = bt.Wallet(name=coldkey_name)
    wallet.unlock_coldkey()

    print(f"🔑 wallet coldkey : {wallet.coldkeypub.ss58_address} ")

    staked_hotkeylist = []
    staked_uidlist = []

    stakeinfo_list = subtensor.get_stake_info_for_coldkey(wallet.coldkeypub.ss58_address)
    for stakeinfo in stakeinfo_list:
        if stakeinfo.netuid == netuid and stakeinfo.stake > min_stake: 
            staked_hotkeylist.append(stakeinfo.hotkey_ss58)
            staked_uidlist.append(stakeinfo.netuid)

    print(f"List : {staked_hotkeylist}")

    subtensor.unstake_multiple(wallet, staked_uidlist, staked_hotkeylist, unstake_all=True)

    min_balance = subtensor.get_balance(wallet.coldkey.ss58_address) - btbalance.Balance(0.0015) # fee
    print(f"🔑 wallet coldkey : {wallet.coldkeypub.ss58_address}, {min_balance} ")

    if min_balance < 0.001:
        print(f"TAO Amount failed: {min_balance}")

    success = subtensor.transfer(
        wallet=wallet,
        dest=destination,
        amount=min_balance,
        wait_for_inclusion=True, # Recommended to wait for inclusion
        wait_for_finalization=False # Can set to True for higher certainty
    )

    if success:
        print(f"Successfully transferred {min_balance.tao} TAO to {destination}")
    else:
        print("TAO transfer failed.")


def register(coldkey_name: str, hotkey_prefix: str, netuid: int, hotkey_indexs: int):
    initWallet(coldkey_name, hotkey_prefix, hotkey_indexs)
    register_all()
    start_log()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bittensor Utility Script")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Unstake command
    unstake_parser = subparsers.add_parser("unstake", help="Unstake all hotkeys above threshold for a netuid")
    unstake_parser.add_argument("--coldkey", required=True, help="Name of the coldkey")
    unstake_parser.add_argument("--netuid", required=True, type=int, help="NetUID to unstake from")
    unstake_parser.add_argument("--amount", type=float, default=None, help="Alpha amount to unstake per hotkey (default: unstake all above 0.1)")

    # Transfer command
    transfer_parser = subparsers.add_parser("transfer", help="transfer all hotkeys above threshold for a netuid")
    transfer_parser.add_argument("--coldkey", required=True, help="Name of the coldkey")
    transfer_parser.add_argument("--destination", required=True, help="Transfer destination")
    # transfer_parser.add_argument("--netuid", required=True, type=int, help="NetUID to unstake from")

    # Unstake_Transfer command
    unstake_transfer_parser = subparsers.add_parser("unstake_transfer", help="transfer all hotkeys above threshold for a netuid")
    unstake_transfer_parser.add_argument("--coldkey", required=True, help="Name of the coldkey")
    unstake_transfer_parser.add_argument("--destination", required=True, help="Transfer destination")
    unstake_transfer_parser.add_argument("--netuid", required=True, type=int, help="NetUID to unstake from")

    # Register command
    register_parser = subparsers.add_parser("register", help="Register a new hotkey for a netuid")
    register_parser.add_argument("--coldkey", required=True, help="Name of the coldkey")
    register_parser.add_argument("--hotkey_prefix", required=True, help="Prefix Name of the hotkey")
    register_parser.add_argument("--netuid", required=True, type=int, help="NetUID to register with")
    register_parser.add_argument('--hotkeys', required=True, type=int, nargs='+', help="List of hotkey surfix")

    args = parser.parse_args()

    if args.command == "unstake":
        unstake(args.coldkey, args.netuid, args.amount)
    elif args.command == "register":
        register(args.coldkey, args.hotkey_prefix, args.netuid, args.hotkeys)
    elif args.command == "transfer":
        asyncio.run(transfer(args.coldkey, args.destination))
    elif args.command == "unstake_transfer":
        asyncio.run(unstake_transfer(args.coldkey, args.netuid, args.destination))


# python main.py unstake --coldkey hiccup_cold2 --netuid 70
# python main.py register --coldkey hiccup_cold --netuid 55 --hotkey_prefix hiccup_hot --hotkeys 48 49 50
# python main.py register --coldkey hiccup_cold1 --netuid 70 --hotkey_prefix hiccup_hot1_ --hotkeys 5
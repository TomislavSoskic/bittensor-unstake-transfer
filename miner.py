import argparse
import bittensor as bt
import bittensor.utils.balance as btbalance
from bittensor.utils import is_valid_ss58_address

from dotenv import load_dotenv
load_dotenv()

print(bt.__version__)


def resolve_dest_coldkey(dest: str) -> str:
    """Accept either a coldkey ss58 address or a local wallet name.

    If `dest` is already a valid ss58 address it is returned as-is; otherwise it
    is treated as a wallet name and resolved to that wallet's coldkey ss58
    (reading the public coldkey only — no password needed).
    """
    if is_valid_ss58_address(dest):
        return dest

    dest_ss58 = bt.Wallet(name=dest).coldkeypub.ss58_address
    print(f"ℹ️  resolved destination wallet '{dest}' -> {dest_ss58}")
    return dest_ss58


def resolve_dest_hotkey(dest_hotkey: str, dest_wallet_name: str) -> str:
    """Accept either a hotkey ss58 address or a hotkey name under the dest wallet.

    A hotkey name (e.g. "000") is resolved to its ss58 via the public hotkey
    (no password needed). Resolving by name requires `--dest` to be a wallet
    name rather than a raw ss58 address.
    """
    if is_valid_ss58_address(dest_hotkey):
        return dest_hotkey

    if is_valid_ss58_address(dest_wallet_name):
        raise ValueError(
            f"--dest-hotkey '{dest_hotkey}' is not an ss58 address and --dest is an "
            f"ss58 address, so the hotkey name can't be resolved. Pass the hotkey ss58 "
            f"address for --dest-hotkey."
        )

    hk_ss58 = bt.Wallet(name=dest_wallet_name, hotkey=dest_hotkey).hotkeypub.ss58_address
    print(f"ℹ️  resolved destination hotkey '{dest_hotkey}' (wallet '{dest_wallet_name}') -> {hk_ss58}")
    return hk_ss58


def transfer_alpha(coldkey_name: str, dest: str, netuid: int = None,
                   amount: float = None, dest_hotkey: str = None):
    """Transfer alpha stake from this coldkey to another coldkey.

    The alpha stays staked (no unstake / slippage) — only ownership moves.

    - `netuid` None  -> sweep every subnet the coldkey has stake on.
    - `netuid` set   -> only that subnet.
    - `amount` None  -> move the full stake on each hotkey.
    - `amount` set   -> move that many alpha from each matching hotkey.
    - `dest_hotkey` None -> alpha stays on its current hotkey (only coldkey owner changes).
    - `dest_hotkey` set  -> alpha is first re-delegated onto that hotkey (move_stake,
      same coldkey/subnet), then ownership is transferred to `dest`. Both steps are
      signed by THIS coldkey, so the destination wallet is never unlocked. The
      destination hotkey must be registered on the subnet.
    """
    subtensor = bt.Subtensor(network="finney")

    dest_coldkey = resolve_dest_coldkey(dest)
    if dest_hotkey is not None:
        dest_hotkey = resolve_dest_hotkey(dest_hotkey, dest)

    wallet = bt.Wallet(name=coldkey_name)
    wallet.unlock_coldkey()

    print(f"🔑 source coldkey: {coldkey_name} ({wallet.coldkeypub.ss58_address})")
    print(f"➡️  destination coldkey: {dest_coldkey}")
    print(f"   subnets: {'ALL' if netuid is None else netuid}")
    if dest_hotkey:
        print(f"   destination hotkey: {dest_hotkey}")

    stakeinfo_list = subtensor.get_stake_info_for_coldkey(wallet.coldkeypub.ss58_address)

    moved = 0
    for stakeinfo in stakeinfo_list:
        if stakeinfo.stake.rao == 0:
            continue
        if netuid is not None and stakeinfo.netuid != netuid:
            continue

        sn = stakeinfo.netuid
        src_hotkey = stakeinfo.hotkey_ss58

        # --- Step 1 (optional): re-delegate onto the destination hotkey ---
        if dest_hotkey and dest_hotkey != src_hotkey:
            move_amount = None if amount is None else btbalance.Balance.from_tao(amount, netuid=sn)
            if move_amount is not None and stakeinfo.stake < move_amount:
                print(f"⚠️  netuid {sn} {src_hotkey}: stake {stakeinfo.stake} < {move_amount}, skipping")
                continue

            print(f"🔀 netuid {sn}: moving {'all' if move_amount is None else move_amount} "
                  f"from {src_hotkey} -> {dest_hotkey} ...")
            mv = subtensor.move_stake(
                wallet=wallet,
                origin_netuid=sn,
                origin_hotkey_ss58=src_hotkey,
                destination_netuid=sn,
                destination_hotkey_ss58=dest_hotkey,
                amount=move_amount,
                move_all_stake=(move_amount is None),
            )
            if not mv.success:
                print(f"❌ netuid {sn} {src_hotkey}: move failed - {mv.message}")
                continue

            # Amount that actually landed on dest_hotkey for this coldkey.
            data = mv.data or {}
            transfer_amount = data["destination_stake_after"] - data["destination_stake_before"]
            xfer_hotkey = dest_hotkey
        else:
            # No hotkey change (or alpha is already on the destination hotkey).
            xfer_hotkey = src_hotkey
            if amount is None:
                transfer_amount = stakeinfo.stake
            else:
                transfer_amount = btbalance.Balance.from_tao(amount, netuid=sn)
                if stakeinfo.stake < transfer_amount:
                    print(f"⚠️  netuid {sn} {src_hotkey}: stake {stakeinfo.stake} < {transfer_amount}, skipping")
                    continue

        if transfer_amount.rao == 0:
            print(f"⚠️  netuid {sn} {xfer_hotkey}: nothing to transfer, skipping")
            continue

        # --- Step 2: change coldkey owner, keep the (possibly new) hotkey ---
        print(f"📋 netuid {sn} {xfer_hotkey}: transferring {transfer_amount} -> {dest_coldkey} ...")
        response = subtensor.transfer_stake(
            wallet=wallet,
            destination_coldkey_ss58=dest_coldkey,
            hotkey_ss58=xfer_hotkey,
            origin_netuid=sn,
            destination_netuid=sn,
            amount=transfer_amount,  # alpha Balance, in subnet units
        )

        if response.success:
            print(f"✅ netuid {sn} {xfer_hotkey}: transferred")
            moved += 1
        else:
            print(f"❌ netuid {sn} {xfer_hotkey}: failed - {response.message}")

    print(f"\nDone. Transferred alpha for {moved} stake position(s).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bittensor alpha transfer (stake -> another coldkey)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Transfer alpha command
    p = subparsers.add_parser("transfer_alpha", help="Transfer alpha stake to another coldkey")
    p.add_argument("--coldkey", required=True, help="Name of the source coldkey wallet")
    p.add_argument("--dest", required=True, help="Destination coldkey: ss58 address or local wallet name")
    p.add_argument("--netuid", type=int, default=None, help="NetUID to transfer (default: all subnets)")
    p.add_argument("--amount", type=float, default=None, help="Alpha amount per hotkey (default: full stake)")
    p.add_argument("--dest-hotkey", dest="dest_hotkey", default=None,
                   help="Re-delegate onto this hotkey (ss58, or hotkey name under --dest wallet) before transferring")

    args = parser.parse_args()

    if args.command == "transfer_alpha":
        transfer_alpha(args.coldkey, args.dest, args.netuid, args.amount, args.dest_hotkey)


# All alpha across all subnets, turbo -> God (stays on current hotkeys):
# python miner.py transfer_alpha --coldkey turbo --dest God
# Onto God's "000" hotkey on subnet 79 (hotkey resolved by name under God's wallet):
# python miner.py transfer_alpha --coldkey turbo --dest God --netuid 79 --dest-hotkey 000
# A fixed amount onto that hotkey:
# python miner.py transfer_alpha --coldkey turbo --dest God --netuid 79 --dest-hotkey 000 --amount 5.0

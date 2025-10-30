## Installation
To install the necessary components, run the following commands:
```
git clone https://github.com/xxxx/auto-login.git
cd auto-login
pip install uv
uv venv
. .venv/bin/activate
uv sync --prerelease=allow
```

## EXAMPLE
```
python main.py unstake --coldkey tigeres-coldkey1 --netuid 55
python main.py register --coldkey hiccup_cold --netuid 55 --hotkey_prefix hiccup_hot --hotkeys 48 49 50


python main.py unstake --coldkey silver-cold20 --netuid 70
python main.py transfer --coldkey silver-cold20 --destination 5FWf69VYBSniEtyQ8416RYrBjXnqdCh2j7az1sC9mKK3bRGL


python main.py unstake --coldkey silver-cold22 --netuid 70
python main.py transfer --coldkey silver-cold22 --destination 5FWf69VYBSniEtyQ8416RYrBjXnqdCh2j7az1sC9mKK3bRGL

----------------------------------------------------------------
-------------- Node 2 ------------------------------------------
----------------------------------------------------------------

chmod +x unstake_batch_node2.sh
./unstake_batch_node2.sh

----------------------------------------------------------------
-------------- Node 1 ------------------------------------------
----------------------------------------------------------------

```


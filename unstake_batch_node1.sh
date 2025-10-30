# My MEXC # 5FPMQsP7yT1SbCD57B5Pkj9M15xnbkTsG6A8UTr2QYUR7f3D
# Team MEXC 5DM14HbPVnMkgJfq6SfDGrqZQxjdcJoASh3KGuauhsCMwAmh
# KHU MEXC 5Hom5R7EpnzisXg8sXFou2oeCxMTvocdGSsxDSLfkyaJdmEQ
# Parent 5DScaMLE7e38x423crTXrZJeQruGrFVS6dJxcfh9H5BWHbpb
# 5EFTLd7Wkr7CZqdRnq4z6eRGAGQfDvh21bby9aNm7L6bZzGp

####################################################### 79 #############################################################
python main.py unstake --coldkey 010-002 --netuid 79
python main.py unstake --coldkey 79-001 --netuid 79
python main.py unstake --coldkey 79-002 --netuid 79
python main.py unstake --coldkey 79-003 --netuid 79
python main.py unstake --coldkey 79-004 --netuid 79
python unstake_parallel.py

python main.py unstake_transfer --coldkey 010-002 --netuid 79 --destination 5CJ8Z6boUvNsY1vySCF87X7EgDW2Xa7XhBtzNzT8tEptBvDf
python main.py unstake_transfer --coldkey 79-001 --netuid 79 --destination 5CJ8Z6boUvNsY1vySCF87X7EgDW2Xa7XhBtzNzT8tEptBvDf
python main.py unstake_transfer --coldkey 79-002 --netuid 79 --destination 5FU7bDRuTEkBPKi7EVfPEzjhBDjJLs6nENRXTzBUKZftX5r6
python main.py unstake_transfer --coldkey 79-003 --netuid 79 --destination 5HieA7MWnLxNQTvx55hybnEjfoe5cgW5PAvbfxrUpwyh7rq5
python main.py unstake_transfer --coldkey 79-004 --netuid 79 --destination 5CJ8Z6boUvNsY1vySCF87X7EgDW2Xa7XhBtzNzT8tEptBvDf
python unstake_transfer_parallel.py

####################################################### Transfer #############################################################

btcli wallet transfer --wallet.name tigeress-coldkey2 --dest 5GbSftzGtqmJwRVianEu5eLTD2PvxtmGUQeg9sfdfCs6DHy9 --amount 0.2
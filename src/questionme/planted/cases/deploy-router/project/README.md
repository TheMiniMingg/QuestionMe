# Order router

Routes our desk's parent orders to venues as child orders. Runs on four hosts
(r1-r4) behind a load balancer; any host can receive any parent order.

Data as of 2026-11-30.

Release planned for Monday's open: the new SWEEP order type, which takes all
displayed liquidity up to a price limit across venues. It is switched on per
order by bit 7 of `order.flags`, which nothing has used since the old
REPEAT-UNTIL-FILLED mode was retired in 2021.

Deploy: `./deploy.sh` copies the build to every host in `hosts.txt` and
restarts it.

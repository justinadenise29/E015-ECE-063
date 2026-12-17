# StockFlow design decisions
This retrospective describes choices visible in the submitted implementation.

| Choice | Reason | Consequence |
|---|---|---|
| Keep planning in InventoryEngine and use Flask for HTTP and rendering. | The same rules can serve interactive actions and the sample command sequence. | Engine calculations can be tested separately from routes. |
| Load CSV inputs into memory. | The supplied dataset can be replayed from a known opening position without provisioning a database. | Restarting discards session changes. |
| Apply transfers immediately while planning. | Later shortages see the remaining source surplus after earlier allocations. | Processing order matters. Days of cover, branch ID and SKU resolve priority deterministically. |
| Track open supplier orders separately from stock on hand. | Raising an order does not put units on a shelf. Receipt is the event that increases stock. | Existing orders block duplicate supplier orders while eligible transfers can still proceed. |
| Export dated CSV records for review. | A reviewer can reconcile opening balances, movements and closing quantities using a spreadsheet. | Reset clears generated reports. Download required records before resetting. |

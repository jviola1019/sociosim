# prep.R CE.rda completejourney/data transactions.rds FOLDER: writes ce.csv and cj.csv
a <- commandArgs(TRUE)
load(a[1])
f <- sapply(CE, is.factor)
CE[f] <- lapply(CE[f], as.character)
write.csv(CE, file.path(a[4], "ce.csv"), row.names = FALSE)

for (n in c("demographics", "campaigns", "coupon_redemptions")) load(file.path(a[2], paste0(n, ".rda")))
d <- as.data.frame(lapply(as.data.frame(demographics), as.character))
sales <- aggregate(sales_value ~ household_id, as.data.frame(readRDS(a[3])), sum)
d <- merge(d, sales, all.x = TRUE)
d$got <- as.integer(d$household_id %in% campaigns$household_id)
d$redeemed <- as.integer(d$household_id %in% coupon_redemptions$household_id)
write.csv(d, file.path(a[4], "cj.csv"), row.names = FALSE)

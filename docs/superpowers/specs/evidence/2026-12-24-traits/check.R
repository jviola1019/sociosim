# check.R h.csv: the same tests with R's own aov, drop1, TukeyHSD, oneway.test and kruskal.test
h <- read.csv(commandArgs(TRUE)[1])
traits <- c("gender", "income", "job", "family", "education", "area", "region")
for (t in c("age", traits, "months")) h[[t]] <- factor(h[[t]])
amount <- function(x) ifelse(x > 0, log(pmax(x, .01)), NA)
kinds <- list(total = log(h$total), food = amount(h$food), `shoes $ buyers` = amount(h$footwear),
              `shoes bought` = as.numeric(h$footwear > 0))
for (o in names(kinds)) {
  h$y <- kinds[[o]]
  d <- drop1(lm(y ~ months + age + gender + income + job + family + education + area + region, h), test = "F")
  cat("\n", o, "joint F:", paste(rownames(d)[-(1:2)], round(d$`F value`[-(1:2)], 2)), "\n")
  for (t in traits) {
    f <- as.formula(paste("y ~", t))
    a <- aov(f, h)
    k <- TukeyHSD(a)[[1]]
    s <- summary(a)[[1]]
    cat(sprintf("  %-10s ANOVA F=%.1f p=%.1e eta2=%.3f | Welch p=%.1e | Kruskal-Wallis p=%.1e | Tukey %d of %d pairs\n",
                t, s$`F value`[1], s$`Pr(>F)`[1], s$`Sum Sq`[1] / sum(s$`Sum Sq`), oneway.test(f, h)$p.value,
                kruskal.test(f, h)$p.value, sum(k[, 4] < .05), nrow(k)))
  }
}

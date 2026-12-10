suppressPackageStartupMessages(library(metafor))
library(jsonlite)
yi <- c(-1.456257944953, -1.068332544622, -1.007840957708)
vi <- c(0.207855693574, 0.152117228329, 0.196659600928)
m <- rma(yi = yi, vi = vi, method = "REML", test = "knha")
# Q und I^2 in der Lehrbuch-Definition (Fixed-Effect-Gewichte), weil der
# Harness genau diese Definition speichert. `metafor` meldet QE/I2 auf Basis
# der Random-Effects-Gewichte; beide Werte stehen im Ergebnis.
w <- 1 / vi
mu <- sum(w * yi) / sum(w)
Qfix <- sum(w * (yi - mu)^2)
I2fix <- max(0, (Qfix - (length(yi) - 1)) / Qfix) * 100
# Hartung-Knapp-Sidak ohne metafor-Truncation.
wstar <- 1 / (vi + m$tau2)
sw <- sum(wstar)
yhat <- sum(wstar * yi) / sw
se_hk <- sqrt(sum(wstar * (yi - yhat)^2) / (sw * (length(yi) - 1)))
tc <- qt(0.975, length(yi) - 1)
out <- list(
  k = m$k,
  estimate = as.numeric(m$beta[1]),
  se = as.numeric(m$se),
  ci_lower = as.numeric(m$ci.lb),
  ci_upper = as.numeric(m$ci.ub),
  hksj_low = yhat - tc * se_hk,
  hksj_high = yhat + tc * se_hk,
  hksj_se = se_hk,
  tau2 = as.numeric(m$tau2),
  I2 = as.numeric(m$I2),
  I2_fixed = I2fix,
  Q = Qfix,
  I2_metafor = as.numeric(m$I2),
  QE_metafor = as.numeric(m$QE),
  p_Q = as.numeric(m$QEp),
  method = m$method,
  test = m$test,
  version = as.character(packageVersion("metafor"))
)
if (length(ai <- c(2, 8, 2)) >= 2) {
  es <- escalc(measure = "OR", ai = c(2, 8, 2), bi = c(23, 10, 38),
               ci = c(14, 23, 10), di = c(11, 4, 30), add = 0)
  mo <- rma(yi = es$yi, vi = es$vi, method = "REML", test = "knha")
  out$lnor_k <- mo$k
  out$lnor_estimate <- as.numeric(mo$beta[1])
  out$lnor_se <- as.numeric(mo$se)
  out$lnor_ci_lower <- as.numeric(mo$ci.lb)
  out$lnor_ci_upper <- as.numeric(mo$ci.ub)
  out$lnor_tau2 <- as.numeric(mo$tau2)
  out$lnor_I2 <- as.numeric(mo$I2)
  out$lnor_Q <- as.numeric(mo$QE)
  w2 <- 1 / es$vi
  mu2 <- sum(w2 * es$yi) / sum(w2)
  Q2 <- sum(w2 * (es$yi - mu2)^2)
  out$lnor_I2_fixed <- max(0, (Q2 - (mo$k - 1)) / Q2) * 100
  ws2 <- 1 / (es$vi + mo$tau2)
  sw2 <- sum(ws2)
  yh2 <- sum(ws2 * es$yi) / sw2
  se2 <- sqrt(sum(ws2 * (es$yi - yh2)^2) / (sw2 * (mo$k - 1)))
  tc2 <- qt(0.975, mo$k - 1)
  out$lnor_hksj_low <- yh2 - tc2 * se2
  out$lnor_hksj_high <- yh2 + tc2 * se2
}
cat(toJSON(out, auto_unbox = TRUE, digits = 12))

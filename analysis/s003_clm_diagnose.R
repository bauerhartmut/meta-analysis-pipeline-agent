# Diagnose zum R-Nachbau von S003: Modellkennzahlen und Aufbau der
# Likelihood, damit die Cluster-Sandwich-Rechnung auf ordinal's eigener
# Likelihood aufsetzen kann statt auf einem Nachbau.
#
#   Rscript analysis/s003_clm_diagnose.R

suppressPackageStartupMessages(library(ordinal))

ordner <- "data/meta_nachbau/s003_debategpt"
mydf <- read.csv(file.path(ordner, "debategpt.csv"), stringsAsFactors = FALSE,
                 check.names = FALSE)
mydf$sideAgreementPostTreatment <- ordered(mydf$sideAgreementPostTreatment)
mydf$sideAgreementPreTreatment <- factor(mydf$sideAgreementPreTreatment,
                                         levels = c(1, 2, 3, 4, 5))
bd <- matrix(c(-4/5, 1/5, 1/5, 1/5, 1/5,
               -3/5, -3/5, 2/5, 2/5, 2/5,
               -2/5, -2/5, -2/5, 3/5, 3/5,
               -1/5, -1/5, -1/5, -1/5, 4/5), ncol = 4)
contrasts(mydf$sideAgreementPreTreatment) <- bd
mydf <- mydf[mydf$treatmentType %in% c("Human-Human", "Human-AI",
                                       "Human-Human, personalized",
                                       "Human-AI, personalized"), ]
mydf$treatmentType <- factor(mydf$treatmentType,
                             levels = c("Human-Human", "Human-AI",
                                        "Human-Human, personalized",
                                        "Human-AI, personalized"))

m <- clm(sideAgreementPostTreatment ~ treatmentType,
         nominal = ~ sideAgreementPreTreatment, data = mydf, link = "logit")

cat("names(model):", paste(names(m), collapse = ", "), "\n")
cat("call:", paste(deparse(m$call), collapse = " "), "\n")
cat("n:", nobs(m), " dof:", m$df, " logLik:", logLik(m), "\n")
cat("coef:", paste(round(coef(m), 6), collapse = ", "), "\n")
cat("se  :", paste(round(sqrt(diag(vcov(m))), 6), collapse = ", "), "\n")
cat("max|grad|:", max(abs(m$gradient)), " conv:", m$convergence$code, "\n")
cat("rho vorhanden:", !is.null(m$rho), "\n")
if (!is.null(m$rho)) {
  cat("names(rho):", paste(names(m$rho), collapse = ", "), "\n")
  cat("rho$w Kopf:", paste(utils::head(m$rho$w), collapse = ", "), "\n")
  cat("laenge rho$w:", length(m$rho$w), "\n")
}
# Laesst sich die Likelihood je Beobachtung aus ordinal selbst gewinnen?
# Dann kann die Score-Matrix in R gebaut werden, ohne die Likelihood
# nachzubauen.
ns <- asNamespace("ordinal")
for (fn in c("clm.newRho", "clm.nll", "getFittedC", "clm.grad_direct")) {
  cat(sprintf("%-16s vorhanden: %s\n", fn,
              exists(fn, envir = ns, inherits = FALSE)))
}
if (exists("clm.newRho", envir = ns, inherits = FALSE)) {
  cat("args(clm.newRho):",
      paste(deparse(args(ordinal:::clm.newRho)), collapse = " "), "\n")
  cat("args(clm.grad_direct):",
      paste(deparse(args(ordinal:::clm.grad_direct)), collapse = " "), "\n")
}
cat("\n--- Quelltext clm.nll ---\n")
print(ordinal:::clm.nll)

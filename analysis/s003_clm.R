# S003 (Salvi et al. 2025): Originalmodell in R, fuer die Nachrechnung.
#
# Dieses Skript ist die Vorlage, aus der `scripts/s003_clm.py` abgeleitet ist.
# Es braucht R mit dem Paket `ordinal` (CRAN) und die Datei `debategpt.csv`
# von huggingface.co/datasets/frasalvi/debategpt im selben Verzeichnis.
#
#   Rscript analysis/s003_clm.R data/meta_nachbau/s003_debategpt
#
# Modellspezifikation unveraendert aus dem Autoren-Notebook
# (github.com/epfl-dlab/debategpt, scripts/regressionAnalysisR.ipynb,
# Zellen 4 und 9): ordered Outcome, Vorbehandlung als nominaler Effekt,
# backward-difference-Kontraste, Referenz Human-Human, logit-Link.

args <- commandArgs(trailingOnly = TRUE)
ordner <- if (length(args) >= 1) args[1] else "data/meta_nachbau/s003_debategpt"
suppressPackageStartupMessages({
  library(ordinal)
  library(readr)
})

mydf <- read_csv(file.path(ordner, "debategpt.csv"), show_col_types = FALSE)

mydf$sideAgreementPostTreatment <- ordered(mydf$sideAgreementPostTreatment)
mydf$sideAgreementPreTreatment <- factor(mydf$sideAgreementPreTreatment,
                                         levels = c(1, 2, 3, 4, 5))
backward.diff <- matrix(c(-4/5, 1/5, 1/5, 1/5, 1/5,
                          -3/5, -3/5, 2/5, 2/5, 2/5,
                          -2/5, -2/5, -2/5, 3/5, 3/5,
                          -1/5, -1/5, -1/5, -1/5, 4/5), ncol = 4)
contrasts(mydf$sideAgreementPreTreatment) <- backward.diff

mydf <- mydf[mydf$treatmentType %in% c("Human-Human", "Human-AI",
                                       "Human-Human, personalized",
                                       "Human-AI, personalized"), ]
mydf$treatmentType <- factor(mydf$treatmentType,
                             levels = c("Human-Human", "Human-AI",
                                        "Human-Human, personalized",
                                        "Human-AI, personalized"))

model <- clm(sideAgreementPostTreatment ~ treatmentType,
             nominal = ~ sideAgreementPreTreatment,
             data = mydf, link = "logit")
print(summary(model))
cat("dof:", model$df, "\n")
cat("n:", nobs(model), "\n")

koef <- coef(model)
se <- sqrt(diag(vcov(model)))
for (name in names(koef)) {
  if (grepl("^treatmentType", name)) {
    cat(sprintf("%-40s logOR %+.4f  SE %.4f  OR %.4f  CI [%.3f; %.3f]\n",
                name, koef[[name]], se[[name]], exp(koef[[name]]),
                exp(koef[[name]] - 1.959964 * se[[name]]),
                exp(koef[[name]] + 1.959964 * se[[name]])))
  }
}

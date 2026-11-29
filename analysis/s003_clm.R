# S003 (Salvi et al. 2025): Originalmodell in R, inklusive Cluster-SE-Varianten.
#
# Modellspezifikation unveraendert aus dem Autoren-Notebook
# (github.com/epfl-dlab/debategpt, scripts/regressionAnalysisR.ipynb,
# Zellen 4 und 9): ordered Outcome, Vorbehandlung als nominaler Effekt,
# backward-difference-Kontraste, Referenz Human-Human, logit-Link.
#
# Aufruf (R kommt aus dem lokalen conda-Environment, siehe
# data/meta_nachbau/phase7_reproduzierbarkeit/README.md):
#
#   Rscript analysis/s003_clm.R <ordner> <ziel.json>
#
# Standardordner: data/meta_nachbau/s003_debategpt
# Standardziel:   data/meta_nachbau/s003_debategpt/s003_clm_r.json
#
# Ergaenzungen gegenueber der ersten Fassung (Phase 6): vollstaendige
# Koeffizienten- und SE-Ausgabe als JSON, zweiter Fit ueber BFGS (das Paper
# nennt einen BFGS-Solver), und cluster-robuste Varianzen nach Liang-Zeger
# (Liang & Zeger 1986), die der Preprint fuer dieses Modell ausdruecklich
# nennt ("cluster-robust estimator (Liang and Zeger, 1986) to adjust for
# inter-debate correlations"). Clustereinheit ist die Debatte (debateID),
# weil Human-Human-Debatten zwei Zeilen je Debatte haben.

args <- commandArgs(trailingOnly = TRUE)
ordner <- if (length(args) >= 1) args[1] else "data/meta_nachbau/s003_debategpt"
ziel <- if (length(args) >= 2) args[2] else file.path(ordner, "s003_clm_r.json")

suppressPackageStartupMessages({
  library(ordinal)
  library(sandwich)
  library(jsonlite)
})

# read.csv statt readr: readr ist im lokalen Environment nicht installiert,
# die Spaltentypen werden unten explizit gesetzt.
mydf <- read.csv(file.path(ordner, "debategpt.csv"), stringsAsFactors = FALSE,
                 check.names = FALSE)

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

# Kontrolle der Kontrastmatrix: bei backward differences summieren die
# SPALTEN zu 0 (jede Spalte ist ein Kontrast ueber die fuenf Stufen), nicht
# die Zeilen. Die Zeilensummen sind -2, -1, 0, 1, 2 und damit absichtlich
# ungleich 0 - genau das unterscheidet die Kodierung von einer
# Treatment-Kodierung.
stopifnot(all(abs(colSums(backward.diff)) < 1e-12))

model <- clm(sideAgreementPostTreatment ~ treatmentType,
             nominal = ~ sideAgreementPreTreatment,
             data = mydf, link = "logit")

# Zweiter Fit mit dem im Paper genannten BFGS-Solver (nur zur Kontrolle der
# Konvergenz; das Modell bleibt identisch). `clm.control(method = "optim")`
# ruft `optim` ohne Methodenangabe auf, und das ist BFGS - genau der Solver,
# den das Paper nennt.
model_bfgs <- clm(sideAgreementPostTreatment ~ treatmentType,
                  nominal = ~ sideAgreementPreTreatment,
                  data = mydf, link = "logit",
                  control = clm.control(method = "optim"))

koef <- coef(model)
se_mod <- sqrt(diag(vcov(model)))

# Liang-Zeger-Cluster-Varianz, Cluster = Debatte.
#   HC0 = CR0 (keine Korrektur),
#   HC1 + cadjust = CR1 mit G/(G-1) (die uebliche Stata-Korrektur).
#
# WICHTIG: `sandwich::estfun.clm` unterstuetzt nur Modelle mit flexiblen
# Schwellen und genau einem Design-Block. Ein `nominal`-Term erzeugt eine
# Liste von Design-Matrizen; `vcovCL` bricht dort mit
#   "estimating functions for scale regression not implemented yet"
# ab. Der Fehler wird hier festgehalten, nicht umgangen: die cluster-robuste
# Rechnung fuer dieses Modell steht in `scripts/s003_clm.py` (Sandwich aus
# analytischen Score-Beitraegen, Brot = modellbasierte Varianz).
cl <- mydf$debateID
vcovcl_ergebnis <- tryCatch({
  list(
    cr0 = vcovCL(model, cluster = cl, type = "HC0"),
    cr1 = vcovCL(model, cluster = cl, type = "HC1", cadjust = TRUE),
    fehler = NULL
  )
}, error = function(e) list(cr0 = NULL, cr1 = NULL,
                            fehler = conditionMessage(e)))
if (is.null(vcovcl_ergebnis$fehler)) {
  se_cr0 <- sqrt(diag(vcovcl_ergebnis$cr0))
  se_cr1 <- sqrt(diag(vcovcl_ergebnis$cr1))
} else {
  se_cr0 <- rep(NA_real_, length(koef))
  se_cr1 <- rep(NA_real_, length(koef))
  names(se_cr0) <- names(se_cr1) <- names(koef)
}

# Anzahl Cluster und Cluster-Groessen als Evidenz.
groessen <- table(cl)
anzahl_cluster <- length(groessen)

sicher <- function(x) ifelse(is.finite(x), x, NA_real_)

eintrag <- function(name) {
  b <- koef[[name]]
  liste <- list(
    name = name,
    log_odds = b,
    se_modell = se_mod[[name]],
    se_cr0 = se_cr0[[name]],
    se_cr1 = se_cr1[[name]],
    or = exp(b),
    ci_modell = exp(b + c(-1, 1) * 1.959964 * se_mod[[name]]),
    ci_cr0 = exp(b + c(-1, 1) * 1.959964 * se_cr0[[name]]),
    ci_cr1 = exp(b + c(-1, 1) * 1.959964 * se_cr1[[name]]),
    p_modell = 2 * pnorm(-abs(b / se_mod[[name]])),
    p_cr0 = 2 * pnorm(-abs(b / se_cr0[[name]])),
    p_cr1 = 2 * pnorm(-abs(b / se_cr1[[name]]))
  )
  liste
}

kontrast_namen <- grep("^treatmentType", names(koef), value = TRUE)
kontraste <- setNames(lapply(kontrast_namen, eintrag), kontrast_namen)

ergebnis <- list(
  r_version = R.version.string,
  ordinal_version = as.character(packageVersion("ordinal")),
  sandwich_version = as.character(packageVersion("sandwich")),
  n = nobs(model),
  n_zeilen_datensatz = nrow(mydf),
  parameter = length(koef),
  dof = model$df,
  dof_autoren = 727,
  loglik = as.numeric(logLik(model)),
  konvergiert = model$convergence$code == 0,
  n_iterationen = model$convergence$niter,
  gradient = as.numeric(max(abs(model$gradient))),
  schwellen = as.numeric(model$alpha),
  schwellen_se = as.numeric(sqrt(diag(vcov(model)))[1:length(model$alpha)]),
  kontraste = kontraste,
  cluster = list(
    variable = "debateID",
    anzahl = anzahl_cluster,
    groessen_tabelle = as.list(table(groessen)),
    max_groesse = as.integer(max(groessen)),
    vcov_cl_typen = c("HC0 (CR0)", "HC1+cadjust (CR1)"),
    vcovcl_fehler = vcovcl_ergebnis$fehler,
    vcovcl_verfuegbar = is.null(vcovcl_ergebnis$fehler),
    hinweis = paste("Liang-Zeger-Sandwich; Cluster = Debatte, weil",
                    "Human-Human-Debatten zwei Zeilen je Debatte haben.")
  ),
  bfgs = list(
    loglik = as.numeric(logLik(model_bfgs)),
    konvergiert = model_bfgs$convergence$code == 0,
    max_koef_differenz = as.numeric(max(abs(coef(model_bfgs) - koef))),
    se_max_differenz = as.numeric(max(abs(sqrt(diag(vcov(model_bfgs))) -
                                           se_mod)))
  )
)

write_json(ergebnis, ziel, auto_unbox = TRUE, digits = 10, pretty = TRUE)

cat("R:", R.version.string, " ordinal:", ergebnis$ordinal_version,
    " sandwich:", ergebnis$sandwich_version, "\n")
cat("n =", ergebnis$n, " Parameter =", ergebnis$parameter,
    " dof =", ergebnis$dof, " (Autoren 727)  logLik =",
    round(ergebnis$loglik, 3), "\n")
cat("Konvergenz:", ergebnis$konvergiert, " Iterationen:", ergebnis$n_iterationen,
    " max|Gradient|:", format(ergebnis$gradient, scientific = TRUE), "\n")
cat("Cluster:", anzahl_cluster, " Debatten, max", ergebnis$cluster$max_groesse,
    "Zeilen je Debatte\n")
cat(sprintf("%-38s %8s %8s %8s %8s %8s\n", "Kontrast", "logOR",
            "SE mod", "SE CR0", "SE CR1", "OR"))
cat("vcovCL verfuegbar:", is.null(vcovcl_ergebnis$fehler), "\n")
if (!is.null(vcovcl_ergebnis$fehler))
  cat("  Grund:", vcovcl_ergebnis$fehler, "\n")
for (k in kontraste) {
  cat(sprintf("%-38s %8.4f %8.4f %8.4f %8.4f %8.4f\n", k$name, k$log_odds,
              k$se_modell, k$se_cr0, k$se_cr1, k$or))
}
cat(sprintf("%-38s %10s %18s %18s %18s\n", "Kontrast", "OR",
            "CI modell", "CI CR0", "CI CR1"))
for (k in kontraste) {
  cat(sprintf("%-38s %10.4f [%.3f; %.3f]     [%.3f; %.3f]     [%.3f; %.3f]\n",
              k$name, k$or,
              k$ci_modell[1], k$ci_modell[2],
              k$ci_cr0[1], k$ci_cr0[2],
              k$ci_cr1[1], k$ci_cr1[2]))
}
cat("BFGS-Kontrolle: logLik", round(ergebnis$bfgs$loglik, 6),
    " max|dKoeff|", format(ergebnis$bfgs$max_koef_differenz, scientific = TRUE),
    "\n")
cat("JSON:", ziel, "\n")

#!/usr/bin/env Rscript
# =============================================================================
# FP plate interpretation for the Tecan Spark export, "Buf-2 map"
#   Aptamer (FAM) + VLP series: K_d, shift above free aptamer, % bound, quality checks, chart
#
# Usage (terminal or RStudio Terminal):
#   Rscript fp_plate_analysis.R  <plate.xlsx>  [out_folder]  [aptamer_name]  [aptamer_nM]  [G]  [exclude_wells]
#   e.g.  Rscript fp_plate_analysis.R Method_smv_full_20261214.xlsx results SMV25 20 1.062 B7,C2
# or open it in RStudio, edit the SETTINGS block and press Source.
# Needs: readxl, ggplot2     install.packages(c("readxl", "ggplot2"))
#
# THE MAP (rows A-H, columns 1-12) - edit the SETTINGS block only if your map changes
#   A1-C12 : aptamer + VLP, 12 concentrations x 3 wells
#            A: 28, 14, 7, 5.5 | B: 4.5, 3.5, 3, 2.3 | C: 1.7, 0.8, 0.4, 0.2  ug/mL (each in 3 wells)
#   D1-E12 : VLP only (no aptamer) = the BLANK, 2 wells per concentration (D: 28 ... 3.5, E: 3 ... 0.2)
#   F1-F3  : fluorescein 1 nM        F4-F6 : fluorescein buffer (10 mM NaOH)
#   F7-F9  : aptamer buffer only = the blank for F10-F12   F10-F12 : free aptamer (no VLP)
#   G1-G3  : VLP blank wells (not used)
#
# THE PIPELINE (identical for every plate, so plates can be compared)
#   1. blank per channel, on raw counts, matched to the well: VLP-only wells at the SAME VLP
#      amount for aptamer + VLP wells; aptamer-buffer wells (F7-F9) for the aptamer-alone wells
#   2. net parallel / perpendicular = raw - blank;  mP = 1000 (G*par - perp) / (G*par + perp)
#   3. flag a well when its total intensity differs > 25 % from the median of its replicates
#   4. binding check: mean of the two highest VLP amounts minus the free aptamer
#         > 100 mP -> "Binds, full curve"  |  >= 10 mP and >= 2 SE -> "Weak binding, no plateau"  |  else "No binding"
#   5. fit: depletion-aware one-site model, window FITTED for a full curve, ASSUMED for weak / no binding;
#      95 % interval from the F criterion. For "no binding" only a lower limit of K_d is meaningful.
# Compare plates by the SHIFT above their own free aptamer and by K_d, never by absolute mP.
# =============================================================================
suppressPackageStartupMessages({ library(readxl); library(ggplot2) })

## ------------------------------ SETTINGS -------------------------------------
args      <- commandArgs(trailingOnly = TRUE)
xlsx_file <- if (length(args) >= 1) args[1] else "plate.xlsx"
out_dir   <- if (length(args) >= 2) args[2] else "."
apt_name  <- if (length(args) >= 3 && nzchar(args[3])) args[3] else "aptamer"
apt_nM    <- if (length(args) >= 4 && nzchar(args[4])) as.numeric(args[4]) else 5        # aptamer in the well (nM)
G         <- if (length(args) >= 5 && nzchar(args[5])) as.numeric(args[5]) else 1.062    # one common G for all plates
exclude   <- if (length(args) >= 6 && nzchar(args[6])) strsplit(args[6], ",")[[1]] else character(0)  # wells to drop by hand

SERIES        <- c(28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2)   # ug/mL VLP
UG_TO_NM_VP1  <- 17.14      # 1 ug/mL VLP = 17.14 nM VP1 (VP1 = 58 kDa)
FLAG_TOL      <- 0.25       # outlier rule (fraction of the replicate median)
ASSUMED_WINDOW <- 217.2    # mP; window fitted on Buf-2 16 Nov with matched blanks, used when a plate has no plateau
G_REF_FLUOR   <- 0.020      # reference polarization of fluorescein (20 mP) for the G check

## ------------------------------ READ THE EXPORT ------------------------------
raw <- as.matrix(read_excel(xlsx_file, sheet = 1, col_names = FALSE, col_types = "text", .name_repair = "minimal"))
read_table <- function(title) {                      # 8 x 12 table (A-H x 1-12) after a title
  start <- which(raw[, 1] == title)[1]
  if (is.na(start)) stop("Table '", title, "' not found in ", xlsx_file)
  tab <- matrix(NA_real_, 8, 12, dimnames = list(LETTERS[1:8], 1:12))
  for (r in (start + 1):min(start + 12, nrow(raw))) {
    if (!is.na(raw[r, 1]) && raw[r, 1] %in% LETTERS[1:8])
      tab[raw[r, 1], ] <- suppressWarnings(as.numeric(raw[r, 2:13]))
  }
  tab
}
par_raw <- read_table("Rawdata (parallel)"); perp_raw <- read_table("Rawdata (perpendicular)")
hdr <- function(pattern) {                           # first value after a header label
  i <- which(grepl(pattern, raw[, 1]))[1]; if (is.na(i)) return(NA_character_)
  v <- raw[i, -1]; v <- v[!is.na(v) & nzchar(v)]; if (length(v)) v[1] else NA_character_
}
cat("File:", basename(xlsx_file), "\n")
cat(sprintf("Header: gain %s | Z %s um | mirror %s | G in file %s | lid lifter %s | %s C\n",
            hdr("^Gain"), hdr("^Z-Position \\["), hdr("^Mirror"), hdr("^G Factor (Manual|Calibrated)"), hdr("^Lid lifter"), hdr("^Temperature")))
cat(sprintf("Analysis: aptamer %s at %g nM, common G = %.3f, VLP 1 ug/mL = %.2f nM VP1\n", apt_name, apt_nM, G, UG_TO_NM_VP1))

## ------------------------------ THE MAP --------------------------------------
wells <- do.call(rbind, lapply(1:7, function(r) do.call(rbind, lapply(1:12, function(cc) {
  role <- "-"; conc <- NA_real_
  if (r <= 3)      { role <- "S"; conc <- SERIES[(r - 1) * 4 + (cc - 1) %/% 3 + 1] }
  else if (r <= 5) { role <- "B"; conc <- SERIES[(r - 4) * 6 + (cc - 1) %/% 2 + 1] }
  else if (r == 6) { role <- c("F", "FB", "AB", "A")[(cc - 1) %/% 3 + 1]; if (role == "A") conc <- 0 }
  else if (cc <= 3) role <- "VB"
  data.frame(well = paste0(LETTERS[r], cc), row = r, col = cc, role = role, conc = conc,
             par = par_raw[r, cc], perp = perp_raw[r, cc], stringsAsFactors = FALSE)
}))))
wells <- wells[wells$role != "-" & !is.na(wells$par) & !is.na(wells$perp), ]

## ------------------------------ BLANK, mP, FLAGS -----------------------------
pool <- c(par = median(wells$par[wells$role == "B"]), perp = median(wells$perp[wells$role == "B"]))
fb   <- c(par = mean(wells$par[wells$role == "FB"]),  perp = mean(wells$perp[wells$role == "FB"]))
ab   <- c(par = mean(wells$par[wells$role == "AB"]),  perp = mean(wells$perp[wells$role == "AB"]))
bl   <- function(role) if (role == "F") fb else pool
# Each well is blanked with the control that matches it: the VLP-only wells AT ITS OWN VLP
# amount for aptamer + VLP wells, the aptamer-buffer wells for the aptamer-alone wells (they
# hold no VLP), NaOH for fluorescein. Everything else keeps the pooled blank. Pooling every
# VLP-only well for all of them, as this script did before, mixes two different backgrounds and
# leaves a false shift of about 12 mP at the lowest VLP amounts, where nothing is bound.
bvec <- function(ch) vapply(seq_len(nrow(wells)), function(i) {
  r <- wells$role[i]
  if (r == "F") return(fb[[ch]])
  if (r == "A") return(if (any(wells$role == "AB")) ab[[ch]] else pool[[ch]])
  if (r == "S") {
    m <- wells[[ch]][wells$role == "B" & !is.na(wells$conc) & wells$conc == wells$conc[i]]
    if (length(m)) return(mean(m))
  }
  pool[[ch]]
}, numeric(1))
wells$npar  <- wells$par  - bvec("par")
wells$nperp <- wells$perp - bvec("perp")
wells$mP    <- ifelse(wells$role %in% c("S", "A", "F"), 1000 * (G * wells$npar - wells$nperp) / (G * wells$npar + wells$nperp), NA_real_)
wells$net   <- G * wells$npar + 2 * wells$nperp
wells$gross <- G * wells$par  + 2 * wells$perp
wells$flag  <- FALSE
for (i in which(wells$role %in% c("S", "A"))) {
  g <- wells$gross[wells$role == wells$role[i] & wells$conc == wells$conc[i]]
  wells$flag[i] <- abs(wells$gross[i] - median(g)) > FLAG_TOL * median(g)
}
wells$flag <- wells$flag | wells$well %in% exclude
wells$use  <- wells$role %in% c("S", "A") & !wells$flag
cat(sprintf("Blank: matched to each VLP amount (%d VLP-only wells); aptamer-alone wells use the %d aptamer-buffer wells.\n    Pooled VLP blank for reference: parallel %.0f, perpendicular %.0f\n", sum(wells$role == "B"), sum(wells$role == "AB"), pool["par"], pool["perp"]))
cat("Flagged / excluded wells:", if (any(wells$flag)) paste(wells$well[wells$flag], collapse = ", ") else "none", "\n")

## ------------------------------ DESCRIPTION ----------------------------------
sam <- wells[wells$role == "S" & wells$use, ]; fre <- wells[wells$role == "A" & wells$use, ]
levels_u <- sort(unique(wells$conc[wells$role == "S"]), decreasing = TRUE)
free_mP <- mean(fre$mP); free_sd <- sd(fre$mP); free_net <- mean(fre$net)
tab <- do.call(rbind, lapply(levels_u, function(cc) { g <- sam[sam$conc == cc, ]
  data.frame(VLP_ug_mL = cc, VLP_nM_VP1 = cc * UG_TO_NM_VP1, n = nrow(g), mP = mean(g$mP), SD = if (nrow(g) > 1) sd(g$mP) else NA_real_,
             shift = mean(g$mP) - free_mP, brightness_vs_free = mean(g$net) / free_net) }))
top2 <- sam$mP[sam$conc %in% levels_u[1:2]]
shift <- mean(top2) - free_mP
se    <- sqrt(var(top2) / length(top2) + free_sd^2 / length(fre$mP))
class <- if (shift > 100) "Binds, full curve" else if (shift >= 10 && shift >= 2 * se) "Weak binding, no plateau" else "No binding detected"

## ------------------------------ FIT ------------------------------------------
fbound <- function(S, A, K) { a <- A + S + K; 2 * S / (a + sqrt(a * a - 4 * A * S)) }
scan_fit <- function(d, A, window = NULL, logK = seq(0, 5, by = 0.002)) {
  S <- d$conc * UG_TO_NM_VP1; y <- d$mP; n <- length(y); sse <- numeric(length(logK)); base <- win <- numeric(length(logK))
  for (i in seq_along(logK)) {
    f <- fbound(S, A, 10^logK[i])
    if (is.null(window)) { b <- coef(lm(y ~ f)); base[i] <- b[1]; win[i] <- b[2] }
    else { win[i] <- window; base[i] <- mean(y - window * f) }
    sse[i] <- sum((y - base[i] - win[i] * f)^2)
  }
  i <- which.min(sse); df <- n - if (is.null(window)) 3 else 2
  ok <- which(sse <= sse[i] * (1 + qf(0.95, 1, df) / df))
  list(K = 10^logK[i], base = base[i], win = win[i], lo = 10^logK[min(ok)], hi = 10^logK[max(ok)],
       lo_edge = min(ok) == 1, hi_edge = max(ok) == length(logK), n = n)
}
use <- rbind(sam, fre)
model <- if (class == "Binds, full curve") "free window" else "assumed window"
ft <- scan_fit(use, apt_nM, window = if (model == "free window") NULL else ASSUMED_WINDOW)
window_used <- ft$win
tab$percent_bound <- 100 * tab$shift / window_used         # estimate: shift / window

## ------------------------------ QUALITY CHECKS -------------------------------
F <- wells[wells$role == "F", ]
f_mP <- mean(F$mP); f_G <- mean((1 + G_REF_FLUOR) / (1 - G_REF_FLUOR) * F$nperp / F$npar)
blank_tot <- G * pool["par"] + 2 * pool["perp"]
sig_blank <- mean(sam$gross) / blank_tot

## ------------------------------ PRINT ----------------------------------------
cat("\n================ RESULT ================\n")
pt <- tab; pt[] <- lapply(pt, function(x) if (is.numeric(x)) round(x, 2) else x); print(pt, row.names = FALSE)
cat(sprintf("\nFree aptamer: %.1f +/- %.1f mP (n = %d)\n", free_mP, free_sd, nrow(fre)))
cat(sprintf("Shift at the two highest VLP amounts (%g and %g ug/mL): %+.1f +/- %.1f mP  (%.1f x its error)\n", levels_u[1], levels_u[2], shift, se, shift / se))
cat(sprintf(">>> %s\n", class))
if (class == "No binding detected") {
  cat(sprintf(">>> K_d is not measurable. With an assumed window of %.0f mP the data exclude K_d below about %.0f ug/mL (%.0f nM VP1).\n",
              ASSUMED_WINDOW, ft$lo / UG_TO_NM_VP1, ft$lo))
} else if (model == "free window") {
  cat(sprintf(">>> K_d = %.2f ug/mL = %.0f nM VP1   (95%% interval %.2f - %.2f ug/mL)   window %.0f mP, baseline %.0f mP\n",
              ft$K / UG_TO_NM_VP1, ft$K, ft$lo / UG_TO_NM_VP1, ft$hi / UG_TO_NM_VP1, ft$win, ft$base))
} else {
  cat(sprintf(">>> K_d is an ESTIMATE: %.0f ug/mL = %.0f nM VP1 (95%% %.0f - %.0f ug/mL), assuming a window of %.0f mP; no plateau, so it is not a measurement.\n",
              ft$K / UG_TO_NM_VP1, ft$K, ft$lo / UG_TO_NM_VP1, ft$hi / UG_TO_NM_VP1, ASSUMED_WINDOW))
}
if (ft$lo_edge || ft$hi_edge) cat("    Note: the 95% interval touches the edge of the K_d scan (1 nM - 100 uM): the data do not pin that side down.\n")
cat("\nChecks:\n")
cat(sprintf(" - fluorescein: %.1f mP at G = %.3f (expect 20 +/- 5). The G giving 20 mP here would be %.3f; this moves absolute mP, not the shift or K_d.\n", f_mP, G, f_G))
cat(sprintf(" - signal over blank (total intensity, samples / VLP-only): %.1f   (< 3 = noisy)\n", sig_blank))
cat(sprintf(" - brightness at the two highest VLP amounts vs free aptamer: %.2f (about 0.7-0.9 is the usual VLP dimming)\n", mean(tab$brightness_vs_free[1:2])))
cat(sprintf(" - free aptamer SD %.1f mP (want <= 5); %s\n", free_sd, if (free_sd > 5) "high: check pipetting / aggregates" else "ok"))
cat(sprintf(" - aptamer %g nM vs K_d %.0f nM: %s\n", apt_nM, ft$K, if (ft$K > 10 * apt_nM) "far below K_d, depletion is negligible" else "close to K_d: the depletion-aware fit matters; use a lower aptamer concentration if you can"))

## ------------------------------ CHART ----------------------------------------
curve <- data.frame(conc = 10^seq(log10(min(levels_u) * 0.8), log10(max(levels_u) * 1.25), length.out = 300))
curve$mP <- ft$base + ft$win * fbound(curve$conc * UG_TO_NM_VP1, apt_nM, ft$K)
p <- ggplot() +
  annotate("rect", xmin = min(levels_u) / 2, xmax = max(levels_u) * 2, ymin = free_mP - 2 * free_sd, ymax = free_mP + 2 * free_sd, fill = "grey70", alpha = 0.35) +
  geom_hline(yintercept = free_mP, colour = "grey35", linetype = "dotted") +
  geom_point(data = wells[wells$use & wells$role == "S", ], aes(conc, mP), colour = "grey45", size = 1.8, alpha = 0.7) +
  geom_errorbar(data = tab[!is.na(tab$SD), ], aes(VLP_ug_mL, ymin = mP - SD, ymax = mP + SD), width = 0.04, colour = "#1F4E79") +
  geom_line(data = tab, aes(VLP_ug_mL, mP), colour = "#1F4E79", linewidth = 0.9) +
  geom_point(data = tab, aes(VLP_ug_mL, mP), colour = "#1F4E79", size = 2.6) +
  geom_point(data = wells[wells$flag & wells$role == "S", ], aes(conc, mP), colour = "#B22222", shape = 4, size = 3, stroke = 1.2)
if (class != "No binding detected")
  p <- p + geom_line(data = curve, aes(conc, mP), colour = "#B22222", linetype = "longdash", linewidth = 0.8)
p <- p +
  scale_x_log10(breaks = levels_u, labels = format(levels_u, trim = TRUE, drop0trailing = TRUE)) +
  labs(x = expression(paste("VLP (", mu, "g/mL)")), y = sprintf("mP (G %.3f, VLP-only blank subtracted)", G),
       title = sprintf("%s (%g nM FAM-aptamer) with norovirus VLPs: %s", apt_name, apt_nM, class),
       subtitle = sprintf("Shift at the two highest VLP amounts: %+.0f +/- %.0f mP%s", shift, se, if (model == "assumed window") " (fit uses an assumed window)" else ""),
       caption = "Grey band = free aptamer +/- 2 SD (noise zone) | grey dots = single wells | blue = mean +/- SD | red dashed = fit | red x = flagged well") +
  theme_bw(base_size = 12) + theme(panel.grid.minor = element_blank(), axis.text.x = element_text(angle = 45, hjust = 1))

## ------------------------------ SAVE -----------------------------------------
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
stamp <- regmatches(basename(xlsx_file), regexpr("[0-9]{8}_[0-9]{6}", basename(xlsx_file)))   # date_time of the run
tag <- gsub("[^A-Za-z0-9_-]+", "", paste0(apt_name, if (length(stamp)) paste0("_", stamp) else ""))
ggsave(file.path(out_dir, paste0(tag, "_chart.png")), p, width = 9, height = 5.2, dpi = 300)
ggsave(file.path(out_dir, paste0(tag, "_chart.pdf")), p, width = 9, height = 5.2)
write.csv(wells[, c("well", "role", "conc", "par", "perp", "mP", "net", "gross", "flag", "use")], file.path(out_dir, paste0(tag, "_wells.csv")), row.names = FALSE)
write.csv(tab, file.path(out_dir, paste0(tag, "_by_VLP.csv")), row.names = FALSE)
summ <- data.frame(plate = basename(xlsx_file), aptamer = apt_name, apt_nM = apt_nM, G = G, free_mP = free_mP, free_SD = free_sd,
                   shift_mP = shift, shift_SE = se, class = class, model = model, Kd_nM_VP1 = ft$K, Kd_ug_mL = ft$K / UG_TO_NM_VP1,
                   CI95_low_ug_mL = ft$lo / UG_TO_NM_VP1, CI95_high_ug_mL = ft$hi / UG_TO_NM_VP1, window_mP = window_used,
                   fluorescein_mP = f_mP, signal_over_blank = sig_blank)
write.csv(summ, file.path(out_dir, paste0(tag, "_summary.csv")), row.names = FALSE)
if (interactive()) print(p)
cat("\nSaved in", normalizePath(out_dir), ":", paste0(tag, "_chart.png/.pdf, _by_VLP.csv, _wells.csv, _summary.csv"), "\n")

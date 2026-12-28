#!/usr/bin/env Rscript
# =============================================================================
# FP pH comparison plate (one VLP amount, aptamer +/- VLP at several pH)
# Map (12 columns = 4 pH x 3 wells):  pH 6 = cols 1-3, 6.5 = 4-6, 7 = 7-9, 7.5 = 10-12
#   row A: aptamer + VLP      row B: aptamer only      row C: VLP only (blank for row A)
#   row E: VLP buffer (blank for row B)                row F: aptamer buffer (check)
#   D1-D3: fluorescein 1 nM   D4-D6: NaOH (fluorescein blank)
# Usage: Rscript fp_ph_comparison.R plate.xlsx [out_folder] [aptamer_name] [aptamer_nM] [VLP_ug_mL] [G]
# Needs readxl, ggplot2.
# Per pH: shift = mP(aptamer + VLP) - mP(aptamer only), its error, Welch t-test, % bound (shift / assumed window),
#         single-point K_d (one VLP amount only: an estimate with an assumed window), FAM brightness at that pH.
# =============================================================================
suppressPackageStartupMessages({ library(readxl); library(ggplot2) })
args <- commandArgs(trailingOnly = TRUE)
xlsx_file <- if (length(args) >= 1) args[1] else "plate.xlsx"
out_dir   <- if (length(args) >= 2) args[2] else "."
apt_name  <- if (length(args) >= 3 && nzchar(args[3])) args[3] else "aptamer"
apt_nM    <- if (length(args) >= 4 && nzchar(args[4])) as.numeric(args[4]) else 20
vlp_ug    <- if (length(args) >= 5 && nzchar(args[5])) as.numeric(args[5]) else 5.5
G         <- if (length(args) >= 6 && nzchar(args[6])) as.numeric(args[6]) else 1.062
PH <- c(6, 6.5, 7, 7.5); UG_TO_NM_VP1 <- 17.14; ASSUMED_WINDOW <- 217.2   # mP, window fitted on Buf-2 16 Nov with matched blanks

raw <- as.matrix(read_excel(xlsx_file, sheet = 1, col_names = FALSE, col_types = "text", .name_repair = "minimal"))
read_table <- function(title) {
  start <- which(raw[, 1] == title)[1]; tab <- matrix(NA_real_, 8, 12, dimnames = list(LETTERS[1:8], 1:12))
  for (r in (start + 1):min(start + 12, nrow(raw))) if (!is.na(raw[r, 1]) && raw[r, 1] %in% LETTERS[1:8]) tab[raw[r, 1], ] <- suppressWarnings(as.numeric(raw[r, 2:13]))
  tab
}
par_raw <- read_table("Rawdata (parallel)"); perp_raw <- read_table("Rawdata (perpendicular)")
hdr <- function(p) { i <- which(grepl(p, raw[, 1]))[1]; v <- raw[i, -1]; v <- v[!is.na(v) & nzchar(v)]; if (length(v)) v[1] else NA }
cat(sprintf("File: %s\nHeader: gain %s | mirror %s | G in file %s | lid lifter %s | %s C\n", basename(xlsx_file), hdr("^Gain"), hdr("^Mirror"), hdr("^G Factor (Manual|Calibrated)"), hdr("^Lid lifter"), hdr("^Temperature")))
cat(sprintf("Analysis: %s %g nM, VLP %g ug/mL (%.1f nM VP1), common G = %.3f\n", apt_name, apt_nM, vlp_ug, vlp_ug * UG_TO_NM_VP1, G))

ph_of <- function(cc) PH[(cc - 1) %/% 3 + 1]
grid <- expand.grid(r = c("A", "B", "C", "E", "F"), cc = 1:12, stringsAsFactors = FALSE)
grid$pH <- ph_of(grid$cc); grid$group <- c(A = "aptamer+VLP", B = "aptamer", C = "VLP only", E = "VLP buffer", F = "aptamer buffer")[grid$r]
grid$par <- par_raw[cbind(match(grid$r, LETTERS[1:8]), grid$cc)]; grid$perp <- perp_raw[cbind(match(grid$r, LETTERS[1:8]), grid$cc)]
blank <- function(grp, ph, ch) mean(grid[[ch]][grid$group == grp & grid$pH == ph])
grid$bpar <- NA; grid$bperp <- NA
for (i in seq_len(nrow(grid))) {                       # blank at the same pH: VLP-only for row A, VLP buffer for row B
  bg <- c("aptamer+VLP" = "VLP only", "aptamer" = "VLP buffer")[grid$group[i]]
  if (!is.na(bg)) { grid$bpar[i] <- blank(bg, grid$pH[i], "par"); grid$bperp[i] <- blank(bg, grid$pH[i], "perp") }
}
grid$npar <- grid$par - grid$bpar; grid$nperp <- grid$perp - grid$bperp
grid$mP <- 1000 * (G * grid$npar - grid$nperp) / (G * grid$npar + grid$nperp); grid$net <- G * grid$npar + 2 * grid$nperp
grid$gross <- G * grid$par + 2 * grid$perp
w <- grid[grid$group %in% c("aptamer+VLP", "aptamer"), ]

res <- do.call(rbind, lapply(PH, function(p) {
  a <- w[w$group == "aptamer+VLP" & w$pH == p, ]; f <- w[w$group == "aptamer" & w$pH == p, ]
  shift <- mean(a$mP) - mean(f$mP); se <- sqrt(var(a$mP) / nrow(a) + var(f$mP) / nrow(f)); tt <- t.test(a$mP, f$mP)
  S <- vlp_ug * UG_TO_NM_VP1
  kd <- function(sh) { if (sh <= 0) return(NA_real_); C <- apt_nM * sh / ASSUMED_WINDOW; if (C >= min(apt_nM, S)) return(0); (apt_nM - C) * (S - C) / C }
  data.frame(pH = p, free_mP = mean(f$mP), free_SD = sd(f$mP), with_VLP_mP = mean(a$mP), with_VLP_SD = sd(a$mP), shift = shift, shift_SE = se,
             shift_over_SE = shift / se, p_value = tt$p.value, percent_bound = 100 * shift / ASSUMED_WINDOW,
             Kd_nM_VP1 = kd(shift), Kd_ug_mL = kd(shift) / UG_TO_NM_VP1, Kd_ug_mL_low = kd(shift + 1.96 * se) / UG_TO_NM_VP1, Kd_ug_mL_high = kd(shift - 1.96 * se) / UG_TO_NM_VP1,
             free_net = mean(f$net), brightness_vs_pH7.5 = NA_real_, VLP_dimming = mean(a$net) / mean(f$net),
             signal_over_blank = mean(f$gross) / mean(grid$gross[grid$group == "VLP buffer" & grid$pH == p]))
}))
res$brightness_vs_pH7.5 <- res$free_net / res$free_net[res$pH == 7.5]
fl <- grid[0, ]; Fp <- par_raw[4, 1:3] - mean(par_raw[4, 4:6]); Fs <- perp_raw[4, 1:3] - mean(perp_raw[4, 4:6])
f_mP <- mean(1000 * (G * Fp - Fs) / (G * Fp + Fs))
blk <- aggregate(cbind(par, perp) ~ group + pH, grid[grid$group %in% c("VLP only", "VLP buffer", "aptamer buffer"), ], mean)

cat("\nBlanks (mean raw counts per well; the three kinds should agree):\n"); print(transform(blk, par = round(par), perp = round(perp)), row.names = FALSE)
cat("\n================ RESULT (one VLP amount, per pH) ================\n")
pr <- res; pr[] <- lapply(pr, function(x) if (is.numeric(x)) round(x, 2) else x); print(pr[, c("pH", "free_mP", "free_SD", "with_VLP_mP", "with_VLP_SD", "shift", "shift_SE", "shift_over_SE", "p_value", "percent_bound")], row.names = FALSE)
cat("\nSingle-point K_d (estimate, assumed window 223 mP; ug/mL VLP, 95% from shift +/- 1.96 SE):\n")
print(pr[, c("pH", "Kd_ug_mL", "Kd_ug_mL_low", "Kd_ug_mL_high")], row.names = FALSE)
cat("\nFAM brightness of the free aptamer relative to pH 7.5, VLP dimming (with / without VLP), signal over blank:\n")
print(pr[, c("pH", "brightness_vs_pH7.5", "VLP_dimming", "signal_over_blank")], row.names = FALSE)
cat(sprintf("\nFluorescein: %.1f mP at G %.3f (expect 20 +/- 5)\n", f_mP, G))

long <- rbind(data.frame(panel = "mP (blank subtracted)", pH = factor(res$pH), cond = "aptamer alone", y = res$free_mP, sd = res$free_SD),
              data.frame(panel = "mP (blank subtracted)", pH = factor(res$pH), cond = sprintf("aptamer + %g ug/mL VLP", vlp_ug), y = res$with_VLP_mP, sd = res$with_VLP_SD))
pts <- data.frame(panel = "mP (blank subtracted)", pH = factor(w$pH), cond = ifelse(w$group == "aptamer", "aptamer alone", sprintf("aptamer + %g ug/mL VLP", vlp_ug)), y = w$mP)
sh <- data.frame(panel = "shift above aptamer alone (mP)", pH = factor(res$pH), cond = "shift", y = res$shift, sd = res$shift_SE)
p <- ggplot() +
  geom_col(data = long, aes(pH, y, fill = cond), position = position_dodge(0.8), width = 0.7) +
  geom_errorbar(data = long, aes(pH, ymin = y - sd, ymax = y + sd, group = cond), position = position_dodge(0.8), width = 0.2) +
  geom_point(data = pts, aes(pH, y, group = cond), position = position_dodge(0.8), size = 1.3, colour = "grey20") +
  geom_col(data = sh, aes(pH, y), fill = "#1F4E79", width = 0.5) + geom_errorbar(data = sh, aes(pH, ymin = y - sd, ymax = y + sd), width = 0.2) +
  geom_text(data = sh, aes(pH, y + sd, label = sprintf("%+.0f", y)), vjust = -0.5, size = 3.5) +
  facet_wrap(~panel, scales = "free_y") + scale_fill_manual(values = c("#9AA5AB", "#C0392B"), name = NULL) +
  labs(x = "pH", y = NULL, title = sprintf("%s (%g nM) with %g ug/mL VLP at different pH", apt_name, apt_nM, vlp_ug),
       caption = "Bars = mean of 3 wells +/- SD (shift: +/- SE), dots = single wells; blank = VLP-only wells (aptamer + VLP) and VLP buffer (aptamer alone) at the same pH") +
  theme_bw(base_size = 12) + theme(legend.position = "bottom", panel.grid.minor = element_blank(), panel.grid.major.x = element_blank())
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
tag <- gsub("[^A-Za-z0-9_-]+", "", paste0(apt_name, "_pH_", regmatches(basename(xlsx_file), regexpr("[0-9]{8}_[0-9]{6}", basename(xlsx_file)))))
ggsave(file.path(out_dir, paste0(tag, "_chart.png")), p, width = 10, height = 5, dpi = 300)
write.csv(res, file.path(out_dir, paste0(tag, "_summary.csv")), row.names = FALSE)
write.csv(grid[, c("r", "cc", "group", "pH", "par", "perp", "mP", "net")], file.path(out_dir, paste0(tag, "_wells.csv")), row.names = FALSE)
cat("\nSaved in", normalizePath(out_dir), ":", paste0(tag, "_chart.png, _summary.csv, _wells.csv"), "\n")

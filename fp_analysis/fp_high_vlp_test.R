#!/usr/bin/env Rscript
# =============================================================================
# High-VLP complementary test (one VLP amount, e.g. 70 ug/mL) for several aptamers on one plate
# Map (rows A-D):
#   A1-3 SMV25 full + VLP | A4-6 SMV25 variable + VLP | A7-9 M6-2 full + VLP | A10-12 M6-2 variable + VLP
#   B1-3 SMV25 full alone | B4-6 SMV25 variable alone | B7-9 M6-2 full alone | B10-12 M6-2 variable alone
#   C1-3  SMV aptamer buffer       C4-6  SMV VLP buffer (blank for the "alone" wells)
#   C7-8  VLP only in SMV buffer   (blank for SMV25 + VLP)
#   C10-11 VLP only in M6-2 buffer (blank for M6-2 + VLP)
#   D1-3  fluorescein 1 nM         D4-6  fluorescein buffer (NaOH)     D7-9  M6-2 VLP buffer (blank for M6-2 alone)
# Usage: Rscript fp_high_vlp_test.R plate.xlsx [out_folder] [aptamer_nM] [VLP_ug_mL] [G]
# Per aptamer: shift = mP(aptamer + VLP) - mP(aptamer alone), SE, Welch t-test, % bound (shift / assumed window),
#              single-point K_d (ONE VLP amount, assumed window: an estimate, not a measurement), VLP dimming.
# Needs readxl, ggplot2.
# =============================================================================
suppressPackageStartupMessages({ library(readxl); library(ggplot2) })
args <- commandArgs(trailingOnly = TRUE)
xlsx_file <- if (length(args) >= 1) args[1] else "plate.xlsx"
out_dir   <- if (length(args) >= 2) args[2] else "."
apt_nM    <- if (length(args) >= 3 && nzchar(args[3])) as.numeric(args[3]) else 20
vlp_ug    <- if (length(args) >= 4 && nzchar(args[4])) as.numeric(args[4]) else 70
G         <- if (length(args) >= 5 && nzchar(args[5])) as.numeric(args[5]) else 1.052
UG_TO_NM_VP1 <- 17.14; ASSUMED_WINDOW <- 217.2      # mP, window fitted on Buf-2 16 Nov with matched blanks (assumption)
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)

raw <- as.matrix(read_excel(xlsx_file, sheet = 1, col_names = FALSE, col_types = "text", .name_repair = "minimal"))
read_table <- function(title) {
  start <- which(raw[, 1] == title)[1]; tab <- matrix(NA_real_, 8, 12, dimnames = list(LETTERS[1:8], 1:12))
  for (r in (start + 1):min(start + 12, nrow(raw))) if (!is.na(raw[r, 1]) && raw[r, 1] %in% LETTERS[1:8]) tab[raw[r, 1], ] <- suppressWarnings(as.numeric(raw[r, 2:13]))
  tab
}
par_raw <- read_table("Rawdata (parallel)"); perp_raw <- read_table("Rawdata (perpendicular)")
hdr <- function(p) { i <- which(grepl(p, raw[, 1]))[1]; v <- raw[i, -1]; v <- v[!is.na(v) & nzchar(v)]; if (length(v)) v[1] else NA }
cat(sprintf("File: %s\nHeader: gain %s | mirror %s | G in file %s | lid lifter %s | %s C\n", basename(xlsx_file), hdr("^Gain"), hdr("^Mirror"), hdr("^G Factor (Manual|Calibrated)"), hdr("^Lid lifter"), hdr("^Temperature")))
cat(sprintf("Analysis: aptamers %g nM, VLP %g ug/mL (%.0f nM VP1), common G = %.3f\n", apt_nM, vlp_ug, vlp_ug * UG_TO_NM_VP1, G))

W <- function(r, cols) paste0(r, cols)
cnt <- function(wells, tab) tab[cbind(substr(wells, 1, 1), as.integer(substring(wells, 2)))]
bl <- function(wells) c(par = mean(cnt(wells, par_raw)), perp = mean(cnt(wells, perp_raw)))
apt <- list(
  "SMV25 full"     = list(vlp = W("A", 1:3),   alone = W("B", 1:3),   b_vlp = W("C", 7:8),   b_alone = W("C", 4:6)),
  "SMV25 variable" = list(vlp = W("A", 4:6),   alone = W("B", 4:6),   b_vlp = W("C", 7:8),   b_alone = W("C", 4:6)),
  "M6-2 full"      = list(vlp = W("A", 7:9),   alone = W("B", 7:9),   b_vlp = W("C", 10:11), b_alone = W("D", 7:9)),
  "M6-2 variable"  = list(vlp = W("A", 10:12), alone = W("B", 10:12), b_vlp = W("C", 10:11), b_alone = W("D", 7:9)))
mp_of <- function(wells, b) {
  p <- cnt(wells, par_raw) - b["par"]; s <- cnt(wells, perp_raw) - b["perp"]
  data.frame(well = wells, mP = 1000 * (G * p - s) / (G * p + s), net = G * p + 2 * s, gross = G * cnt(wells, par_raw) + 2 * cnt(wells, perp_raw))
}
res <- list(); pts <- list()
for (n in names(apt)) {
  a <- apt[[n]]; bv <- bl(a$b_vlp); ba <- bl(a$b_alone)
  d1 <- mp_of(a$vlp, bv); d0 <- mp_of(a$alone, ba); d1$state <- "aptamer + VLP"; d0$state <- "aptamer alone"; d1$aptamer <- d0$aptamer <- n
  pts[[n]] <- rbind(d0, d1)
  shift <- mean(d1$mP) - mean(d0$mP); se <- sqrt(var(d1$mP) / 3 + var(d0$mP) / 3); tt <- t.test(d1$mP, d0$mP)
  S <- vlp_ug * UG_TO_NM_VP1
  kd <- function(sh) { if (sh <= 0) return(NA_real_); C <- apt_nM * sh / ASSUMED_WINDOW; if (C >= min(apt_nM, S)) return(0); (apt_nM - C) * (S - C) / C }
  res[[n]] <- data.frame(aptamer = n, free_mP = mean(d0$mP), free_SD = sd(d0$mP), with_VLP_mP = mean(d1$mP), with_VLP_SD = sd(d1$mP),
    shift = shift, shift_SE = se, shift_over_SE = shift / se, p_value = tt$p.value, percent_bound = 100 * shift / ASSUMED_WINDOW,
    Kd_est_ug_mL = kd(shift) / UG_TO_NM_VP1, Kd_est_low = kd(shift + 1.96 * se) / UG_TO_NM_VP1, Kd_est_high = kd(shift - 1.96 * se) / UG_TO_NM_VP1,
    VLP_dimming = mean(d1$net) / mean(d0$net), signal_over_blank = mean(d0$gross) / mean(cnt(a$b_alone, par_raw) * G + 2 * cnt(a$b_alone, perp_raw)))
}
res <- do.call(rbind, res); pts <- do.call(rbind, pts); rownames(res) <- NULL

cat("\n================ RESULT (aptamer + VLP vs aptamer alone, same buffer) ================\n")
print(format(transform(res, free_mP = round(free_mP, 1), free_SD = round(free_SD, 1), with_VLP_mP = round(with_VLP_mP, 1), with_VLP_SD = round(with_VLP_SD, 1),
                       shift = round(shift, 1), shift_SE = round(shift_SE, 1), shift_over_SE = round(shift_over_SE, 1), p_value = signif(p_value, 2),
                       percent_bound = round(percent_bound, 0), Kd_est_ug_mL = round(Kd_est_ug_mL, 0), Kd_est_low = round(Kd_est_low, 0),
                       Kd_est_high = round(Kd_est_high, 0), VLP_dimming = round(VLP_dimming, 2), signal_over_blank = round(signal_over_blank, 1)), nsmall = 0), row.names = FALSE)

# fluorescein check
fl <- mp_of(W("D", 1:3), bl(W("D", 4:6)))
cat(sprintf("\nChecks:\n - fluorescein 1 nM: %s mP at G = %.3f (expect 20 +/- 5); net signal %.1f x its buffer\n", paste(round(fl$mP, 1), collapse = ", "), G,
            mean(cnt(W("D", 1:3), par_raw) - bl(W("D", 4:6))["par"]) / bl(W("D", 4:6))["par"]))
cat(" - the blank is flat: VLP-only vs VLP-buffer counts (parallel): SMV", round(bl(W("C", 7:8))["par"]), "vs", round(bl(W("C", 4:6))["par"]),
    "| M6-2", round(bl(W("C", 10:11))["par"]), "vs", round(bl(W("D", 7:9))["par"]), "\n")
cat(" - Kd_est is a single-point estimate with an ASSUMED window of", ASSUMED_WINDOW, "mP; it is not a measurement.\n")

write.csv(res, file.path(out_dir, "high_VLP_summary.csv"), row.names = FALSE)
write.csv(pts, file.path(out_dir, "high_VLP_wells.csv"), row.names = FALSE)

pts$aptamer <- factor(pts$aptamer, levels = names(apt)); pts$state <- factor(pts$state, levels = c("aptamer alone", "aptamer + VLP"))
mm <- aggregate(mP ~ aptamer + state, pts, mean); ss <- aggregate(mP ~ aptamer + state, pts, sd); mm$sd <- ss$mP
lab <- res; lab$aptamer <- factor(lab$aptamer, levels = names(apt))
lab$txt <- sprintf("+%.0f \u00b1 %.0f mP\n(%.0f %% bound)", lab$shift, lab$shift_SE, lab$percent_bound)
lab$y <- pmax(mm$mP[mm$state == "aptamer + VLP"] + mm$sd[mm$state == "aptamer + VLP"], 0) + 14
cols <- c("aptamer alone" = "#8a8a8a", "aptamer + VLP" = "#257de0")
p <- ggplot(mm, aes(aptamer, mP, fill = state)) +
  geom_col(position = position_dodge(0.7), width = 0.6) +
  geom_errorbar(aes(ymin = mP - sd, ymax = mP + sd), position = position_dodge(0.7), width = 0.18, linewidth = 0.5) +
  geom_point(data = pts, aes(y = mP, group = state), position = position_dodge(0.7), shape = 21, fill = "white", size = 1.8) +
  geom_text(data = lab, aes(aptamer, y, label = txt), inherit.aes = FALSE, size = 3.2, lineheight = 0.95) +
  scale_fill_manual(values = cols, name = NULL) + expand_limits(y = max(lab$y) + 25) +
  labs(x = NULL, y = "mP (blank-subtracted, G 1.052)",
       title = sprintf("Complementary test: aptamers (20 nM) with %g ug/mL VLP", vlp_ug),
       subtitle = "Bars = mean of 3 wells, bars on top = SD, circles = wells. Label = shift above own free aptamer; % bound uses an assumed window (223 mP).") +
  theme_minimal(base_size = 11) + theme(legend.position = "top", panel.grid.major.x = element_blank(), plot.subtitle = element_text(size = 8.5, colour = "grey35"))
ggsave(file.path(out_dir, "high_VLP_chart.png"), p, width = 8.5, height = 5.2, dpi = 200)
cat("\nSaved in", out_dir, ": high_VLP_chart.png, high_VLP_summary.csv, high_VLP_wells.csv\n")

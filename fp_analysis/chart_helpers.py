"""Helpers for xlsxwriter scatter charts."""
def add_conc_labels(chart, sheet, row0, n, col_x, col_label, col_zero, first_index, size=8):
    """Print every measured VLP amount under the x axis of a log scatter chart (a log axis only labels 0.1, 1, 10 ...).
    One invisible one-point series per amount sits on the x axis (x = amount, y = axis minimum) and its data label shows the
    series name, which is read from a text cell (col_label). Labels are rotated so they do not overlap.
    The caller hides the axis' own number labels ('label_position': 'none') and drops these series from the legend:
    legend 'delete_series' = list(range(first_index, first_index + n)). Returns that list."""
    for i in range(n):
        r = row0 + i
        chart.add_series({'name': [sheet, r, col_label], 'categories': [sheet, r, col_x, r, col_x], 'values': [sheet, r, col_zero, r, col_zero],
                          'marker': {'type': 'none'}, 'line': {'none': True},
                          'data_labels': {'series_name': True, 'value': False, 'position': 'below', 'font': {'size': size, 'rotation': -90, 'color': '404040'}}})
    return list(range(first_index, first_index + n))

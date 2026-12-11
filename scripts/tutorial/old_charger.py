# How long does the e-bike battery take to charge?
# An old script. It does not use showwork, and nobody changed it.
battery_wh = 500
charger_w = 120
efficiency = 0.85

power_in = charger_w * efficiency
fast_hours = 0.8 * battery_wh / power_in

# The last part charges more and more slowly, so step through it.
level = 0.8
slow_hours = 0.0
dt = 0.01
while level < 0.99:
    rate = power_in * (1 - level) / 0.2
    level += rate * dt / battery_wh
    slow_hours += dt

total_hours = fast_hours + slow_hours

# The battery level over time, for a chart.
times, levels = [], []
t, charge = 0.0, 0.0
while charge < 0.99:
    times.append(t)
    levels.append(100 * charge)
    rate = power_in if charge < 0.8 else power_in * (1 - charge) / 0.2
    charge += rate * 0.05 / battery_wh
    t += 0.05

print(f"Fast part: {fast_hours:.2f} h")
print(f"Slow part: {slow_hours:.2f} h")
print(f"Total:     {total_hours:.2f} h")

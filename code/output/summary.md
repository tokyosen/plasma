# VESPA plasma analysis

Results produced by `code/main.py` from the configurations in `code/config/`.

## A) Vacuum - outgassing flux and effective pumping speed

| quantity | value | unit | note |
|---|---|---|---|
| chamber volume | 100.5 | L |  |
| growth points used | 39 |  |  |
| pressure growth rate | 4.553e-07 | mbar/s | linear fit |
| growth rate error | 4.883e-09 | mbar/s |  |
| outgassing flux F0 | 4.577e-05 | mbar L/s | V * dp/dt |
| outgassing flux F0 | 4.577e-06 | Pa m3/s |  |
| linear fit R2 | 0.9958 |  |  |
| decay time constant tau | 3.28 | s |  |
| limit pressure p0 | 6.583e-05 | mbar |  |
| initial pressure pi | 1.530e-04 | mbar |  |
| effective pumping speed S | 30.65 | L/s |  |
| S / nominal speed | 0.9289 |  |  |
| nominal pumping speed | 33 | L/s |  |
| connection conductance C | 430.9 | L/s |  |
| outgassing flux F0 | 0.002018 | mbar L/s | S * p0 |
| flux ratio decay/growth | 44.09 |  | should be close to 1 |
| exponential fit R2 | 0.9732 |  |  |

![A1_pressure_growth](A_vacuum/A1_pressure_growth.png)

[ROOT canvas](A_vacuum/A1_pressure_growth.root)

![A2_pressure_decay](A_vacuum/A2_pressure_decay.png)

[ROOT canvas](A_vacuum/A2_pressure_decay.root)

**Warnings**

- F0 from the pump-down phase (2.018e-03 mbar L/s) differs from the growth value (4.577e-05 mbar L/s) by a factor 44.1; the limit pressure is not set by the outgassing load alone

## B) Filament voltage-current characteristics, temperature and thermionic emission

| quantity | value | unit | note |
|---|---|---|---|
| points | 36 |  |  |
| current range | 0.1 - 6.5 | A |  |
| voltage range | 0.01 - 9.27 | V |  |
| emissivity used | 0.4644 |  | fitted |
| emissivity error | 0.01241 |  |  |
| nominal emissivity | 0.3 |  |  |
| relative rms V residual | 0.1698 |  |  |
| temperature at maximum current | 2302 | K |  |
| resistance at maximum current | 1.426 | ohm |  |
| maximum filament power | 60.25 | W |  |
| work function | 4.55 | eV |  |
| Richardson constant | 7.000e+05 | A m-2 K-2 |  |
| emission current density at maximum temperature | 406.3 | A m-2 |  |

![B1_filament_vi](B_filament/B1_filament_vi.png)

[ROOT canvas](B_filament/B1_filament_vi.root)

![B2_filament_temperature](B_filament/B2_filament_temperature.png)

[ROOT canvas](B_filament/B2_filament_temperature.root)

![B3_thermionic_emission](B_filament/B3_thermionic_emission.png)

[ROOT canvas](B_filament/B3_thermionic_emission.root)

## C) DC discharge characteristics and Paschen curve

| quantity | value | unit | note |
|---|---|---|---|
| discharge curves parsed | 6 |  |  |
| discharge voltage for comparison | 60 | V |  |
| ignition current threshold | 50 | mA |  |
| filament scan pressure | 0.002 | mbar |  |
| filament scan curves | 3 |  |  |
| pressure scan filament current | 6.2 | A |  |
| pressure scan curves | 3 |  |  |
| emitting area | 0.7854 | cm2 |  |
| Richardson coefficient | 7.000e+05 | A m-2 K-2 |  |
| work function | 4.55 | eV |  |
| Paschen minimum pressure | 0.009 | mbar |  |
| Paschen minimum voltage | 19.7 | V |  |
| Paschen points | 14 |  |  |
| filament current (Paschen run) | 6.2 | A |  |
| filament voltage (Paschen run) | 9.07 | V |  |

**Discharge curves**

| p [mbar] | I_f [A] | V_f [V] | points | I at 60 V [mA] | ignition [V] |
|---|---|---|---|---|---|
| 0.0019 | 6.2 | 8.68 | 59 | 212.8 | 24.06 |
| 0.00196 | 6 | 8.15 | 59 | 123.1 | 23.65 |
| 0.002 | 6.4 | 9.22 | 40 | 429 | 23.72 |
| 4.100e-04 | 6.2 | 8.72 | 45 | 235.7 | 24.38 |
| 0.0375 | 6.2 | 8.72 | 93 | 168.3 | 32.73 |
| 0.04 | 6.2 | 8.72 | 57 | 1380 | 20.6 |

**Richardson-law comparison**

| I_f [A] | T [K] | I measured at 60 V [mA] | I Richardson [mA] | ratio |
|---|---|---|---|---|
| 6 | 2174 | 123.1 | 7.378 | 0.05993 |
| 6.2 | 2226 | 212.8 | 13.57 | 0.06375 |
| 6.4 | 2277 | 429 | 24.18 | 0.05636 |

**DC Paschen curve**

| p [mbar] | V breakdown [V] |
|---|---|
| 1.080e-04 | 29 |
| 4.900e-04 | 30.3 |
| 0.00105 | 25.2 |
| 0.00408 | 23 |
| 0.00503 | 20.5 |
| 0.00609 | 20.1 |
| 0.007 | 21.3 |
| 0.0078 | 20.8 |
| 0.009 | 19.7 |
| 0.0095 | 20.6 |
| 0.0105 | 20.4 |
| 0.025 | 20 |
| 0.05 | 32.8 |
| 0.4 | 39.7 |

![C1_filament_current_curves](C_discharge/C1_filament_current_curves.png)

[ROOT canvas](C_discharge/C1_filament_current_curves.root)

![C2_pressure_curves](C_discharge/C2_pressure_curves.png)

[ROOT canvas](C_discharge/C2_pressure_curves.root)

![C3_richardson](C_discharge/C3_richardson.png)

[ROOT canvas](C_discharge/C3_richardson.root)

![C4_paschen_dc](C_discharge/C4_paschen_dc.png)

[ROOT canvas](C_discharge/C4_paschen_dc.root)

**Warnings**

- 0.0019 mbar: current 1.8 labelled 'A', read as 1.8 mA
- 0.0019 mbar: current 2 labelled 'A', read as 2 mA

## D) RF discharge - resonance curve and RF Paschen curve

| quantity | value | unit | note |
|---|---|---|---|
| pressure of the resonance run | 6.710e-05 | mbar |  |
| resonance frequency | 4.003 | MHz |  |
| resonance FWHM | 0.7757 | MHz |  |
| quality factor Q | 5.16 |  |  |
| peak-to-peak voltage at resonance | 8.88 | V |  |
| Lorentzian fit R2 | 0.9888 |  |  |
| RF Paschen points | 12 |  |  |
| RF electrode voltage gain | 10 |  |  |
| RF Paschen minimum pressure | 0.05 | mbar |  |
| RF Paschen minimum voltage | 16.8 | V | amplitude |
| DC Paschen minimum pressure | 0.009 | mbar |  |
| RF/DC minimum pressure ratio | 5.556 |  |  |

**Resonance curve**

| f [MHz] | V pp [V] |
|---|---|
| 1.5 | 1.31 |
| 2 | 1.96 |
| 2.5 | 1.82 |
| 3 | 2.26 |
| 3.25 | 3.12 |
| 3.5 | 4.04 |
| 3.6 | 4.8 |
| 3.7 | 5.76 |
| 3.8 | 7.12 |
| 3.9 | 8.24 |
| 4 | 8.88 |
| 4.1 | 8.56 |
| 4.2 | 7.2 |
| 4.3 | 5.84 |
| 4.4 | 4.88 |
| 4.5 | 4.08 |
| 5 | 1.74 |
| 5.5 | 1.08 |
| 6 | 0.74 |

**RF Paschen curve**

| p [mbar] | amplitude [V] |
|---|---|
| 0.003 | 27.2 |
| 0.005 | 27.6 |
| 0.0058 | 29.1 |
| 0.01 | 22.4 |
| 0.02 | 18.8 |
| 0.03 | 18 |
| 0.05 | 16.8 |
| 0.06 | 17.2 |
| 0.08 | 17.2 |
| 0.1 | 17.6 |
| 0.5 | 20 |
| 1 | 24 |

![D1_resonance](D_rf/D1_resonance.png)

[ROOT canvas](D_rf/D1_resonance.root)

![D2_paschen_rf](D_rf/D2_paschen_rf.png)

[ROOT canvas](D_rf/D2_paschen_rf.root)

![D3_paschen_comparison](D_rf/D3_paschen_comparison.png)

[ROOT canvas](D_rf/D3_paschen_comparison.root)

## E) Langmuir probes - plasma parameters

| quantity | value | unit | note |
|---|---|---|---|
| measurements analysed | 12 |  |  |
| median electron temperature | 0.0225 | eV |  |
| temperature range | 0.013 - 0.776 | eV |  |
| median electron density | 7.335e+17 | m-3 |  |
| density range | 7.30e+12 - 4.70e+18 | m-3 |  |
| median T_e (right) | 0.0145 | eV |  |
| median n_e (right) | 3.420e+18 | m-3 |  |
| median T_e (left) | 0.0465 | eV |  |
| median n_e (left) | 7.138e+16 | m-3 |  |
| median ionization fraction | 0.003356 |  |  |
| ionization fraction range | 3.36e-08 - 2.12e-02 |  |  |

**Langmuir probe parameters**

| label | discharge voltage [V] | position | pressure [mbar] | filament current [A] | T_e [eV] | n_e [m-3] | V_p [V] | n_0 [m-3] | f |
|---|---|---|---|---|---|---|---|---|---|
| 30 V, right | 30 | right | 0.009 | 6.2 | 0.013 | 1.377e+18 | 0.047 | 2.173e+20 | 0.006297 |
| 30 V, left | 30 | left | 0.009 | 6.2 | 0.049 | 6.500e+16 | 0.229 | 2.173e+20 | 2.991e-04 |
| 40 V, right | 40 | right | 0.009 | 6.2 | 0.017 | 3.019e+18 | 0.068 | 2.173e+20 | 0.0137 |
| 40 V, left | 40 | left | 0.009 | 6.2 | 0.776 | 1.500e+13 | -5.47 | 2.173e+20 | 6.903e-08 |
| 50 V, right | 50 | right | 0.009 | 6.2 | 0.015 | 3.208e+18 | 0.063 | 2.173e+20 | 0.01455 |
| 50 V, left | 50 | left | 0.009 | 6.2 | 0.583 | 7.298e+12 | -4.607 | 2.173e+20 | 3.359e-08 |
| 60 V, right | 60 | right | 0.009 | 6.2 | 0.014 | 3.631e+18 | 0.06 | 2.173e+20 | 0.01644 |
| 60 V, left | 60 | left | 0.009 | 6.2 | 0.044 | 7.776e+16 | 0.177 | 2.173e+20 | 3.577e-04 |
| 70 V, right | 70 | right | 0.009 | 6.2 | 0.014 | 4.700e+18 | 0.065 | 2.173e+20 | 0.02117 |
| 70 V, left | 70 | left | 0.009 | 6.2 | 0.032 | 7.978e+16 | 0.115 | 2.173e+20 | 3.670e-04 |
| 80 V, right | 80 | right | 0.009 | 6.2 | 0.015 | 4.669e+18 | 0.065 | 2.173e+20 | 0.02104 |
| 80 V, left | 80 | left | 0.009 | 6.2 | 0.028 | 9.008e+16 | 0.088 | 2.173e+20 | 4.144e-04 |

![E1_temperature_vs_discharge_voltage_right](E_langmuir/E1_temperature_vs_discharge_voltage_right.png)

[ROOT canvas](E_langmuir/E1_temperature_vs_discharge_voltage_right.root)

![E2_density_vs_discharge_voltage_right](E_langmuir/E2_density_vs_discharge_voltage_right.png)

[ROOT canvas](E_langmuir/E2_density_vs_discharge_voltage_right.root)

![E3_potential_vs_discharge_voltage_right](E_langmuir/E3_potential_vs_discharge_voltage_right.png)

[ROOT canvas](E_langmuir/E3_potential_vs_discharge_voltage_right.root)

![E4_ionization_vs_discharge_voltage_right](E_langmuir/E4_ionization_vs_discharge_voltage_right.png)

[ROOT canvas](E_langmuir/E4_ionization_vs_discharge_voltage_right.root)

![E1_temperature_vs_discharge_voltage_left](E_langmuir/E1_temperature_vs_discharge_voltage_left.png)

[ROOT canvas](E_langmuir/E1_temperature_vs_discharge_voltage_left.root)

![E2_density_vs_discharge_voltage_left](E_langmuir/E2_density_vs_discharge_voltage_left.png)

[ROOT canvas](E_langmuir/E2_density_vs_discharge_voltage_left.root)

![E3_potential_vs_discharge_voltage_left](E_langmuir/E3_potential_vs_discharge_voltage_left.png)

[ROOT canvas](E_langmuir/E3_potential_vs_discharge_voltage_left.root)

![E4_ionization_vs_discharge_voltage_left](E_langmuir/E4_ionization_vs_discharge_voltage_left.png)

[ROOT canvas](E_langmuir/E4_ionization_vs_discharge_voltage_left.root)

![E1_temperature_vs_discharge_voltage_both](E_langmuir/E1_temperature_vs_discharge_voltage_both.png)

[ROOT canvas](E_langmuir/E1_temperature_vs_discharge_voltage_both.root)

![E2_density_vs_discharge_voltage_both](E_langmuir/E2_density_vs_discharge_voltage_both.png)

[ROOT canvas](E_langmuir/E2_density_vs_discharge_voltage_both.root)

![E3_potential_vs_discharge_voltage_both](E_langmuir/E3_potential_vs_discharge_voltage_both.png)

[ROOT canvas](E_langmuir/E3_potential_vs_discharge_voltage_both.root)

![E4_ionization_vs_discharge_voltage_both](E_langmuir/E4_ionization_vs_discharge_voltage_both.png)

[ROOT canvas](E_langmuir/E4_ionization_vs_discharge_voltage_both.root)

**Warnings**

- 40 V, left: negative saturation current in the fit; point kept but unreliable
- 50 V, left: negative saturation current in the fit; point kept but unreliable

## F) Ion acoustic wave propagation

| quantity | value | unit | note |
|---|---|---|---|
| argon pressure | 4.800e-04 | mbar |  |
| RF voltage | 70 | V |  |
| RF current | 0.84 | A |  |
| filament current | 6.5 | A |  |
| phase points | 2 |  |  |
| phase velocity | 1745 | m/s |  |
| phase velocity error | - | m/s |  |
| electron temperature used | 1.163 | eV | langmuir.json |
| electron temperature implied by v_phase | 1.261 | eV |  |
| ion sound speed | 1676 | m/s | from T_e |
| mach number | 1.041 |  |  |
| damping length | 0.6384 | m |  |
| damping length error | 0.03965 | m |  |
| electron-neutral collision frequency | 5250 | s-1 |  |
| neutral density from damping | 3.493e+17 | m-3 |  |
| neutral density from ideal gas | 1.159e+19 | m-3 |  |
| density ratio | 0.03014 |  | damping / ideal gas |
| damping fit R2 | 0.9813 |  |  |

**Phase measurements**

| distance [cm] | arrival time [us] |
|---|---|
| 0 | 16.4 |
| 1 | 22.13 |

**Amplitude measurements**

| distance [cm] | V pp [V] |
|---|---|
| 0 | 2.259 |
| 5 | 2.148 |
| 10 | 2.023 |
| 15 | 1.873 |
| 20 | 1.713 |
| 25 | 1.6 |
| 30 | 1.399 |

![F1_phase_velocity](F_ion_acoustic/F1_phase_velocity.png)

[ROOT canvas](F_ion_acoustic/F1_phase_velocity.root)

![F2_damping](F_ion_acoustic/F2_damping.png)

[ROOT canvas](F_ion_acoustic/F2_damping.root)

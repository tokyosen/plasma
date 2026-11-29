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

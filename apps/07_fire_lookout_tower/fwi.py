"""Canadian Forest Fire Weather Index (FWI) system.

Implements the full 6-component FWI system following Van Wagner (1987):
  FFMC — Fine Fuel Moisture Code
  DMC  — Duff Moisture Code
  DC   — Drought Code
  ISI  — Initial Spread Index
  BUI  — Buildup Index
  FWI  — Fire Weather Index

The system is stateful: each component depends on yesterday's value.
Call `update(...)` once per day with the daily weather observations.

Reference:
  Van Wagner, C.E. (1987). Development and Structure of the Canadian Forest
  Fire Weather Index System. Canadian Forestry Service, Technical Report 35.
"""

import math


# Initial reference values (Van Wagner 1987, Table 1)
_FFMC_PREV_DEFAULT = 85.0
_DMC_PREV_DEFAULT = 6.0
_DC_PREV_DEFAULT = 15.0


class FWICalculator:
    """Stateful daily FWI calculator.

    Usage::

        fwi = FWICalculator()
        for day in weather_records:
            result = fwi.update(
                temp=day.t2m,        # °C
                rh=day.rh,           # %
                wind=day.wind_speed, # km/h
                rain=day.rain_mm,    # mm (24h)
                month=day.month,     # 1-12
            )
            print(result)
    """

    def __init__(self, ffmc0=_FFMC_PREV_DEFAULT, dmc0=_DMC_PREV_DEFAULT, dc0=_DC_PREV_DEFAULT):
        self._ffmc = ffmc0
        self._dmc = dmc0
        self._dc = dc0

    @property
    def ffmc(self): return self._ffmc

    @property
    def dmc(self): return self._dmc

    @property
    def dc(self): return self._dc

    def update(self, temp: float, rh: float, wind: float, rain: float, month: int) -> dict:
        """Compute today's FWI components.

        Parameters
        ----------
        temp : float
            Noon temperature (°C).
        rh : float
            Noon relative humidity (%).
        wind : float
            Noon wind speed (km/h).
        rain : float
            24-hour rainfall (mm) measured at noon.
        month : int
            Calendar month (1–12), used for DC day-length adjustment.

        Returns
        -------
        dict
            Keys: ``ffmc``, ``dmc``, ``dc``, ``isi``, ``bui``, ``fwi``,
            ``danger_class``, ``danger_label``.
        """
        rh = min(rh, 99.9)  # cap relative humidity

        # ---- FFMC ----
        wm = 147.2 * (101 - self._ffmc) / (59.5 + self._ffmc)  # moisture content
        if rain > 0.5:
            rf = rain - 0.5
            if wm <= 150.0:
                wm += 42.5 * rf * math.exp(-100.0 / (251.0 - wm)) * (1.0 - math.exp(-6.93 / rf))
            else:
                wm += 0.0015 * (wm - 150.0) ** 2 * rf ** 0.5
            wm = min(wm, 250.0)

        ed = 0.942 * rh ** 0.679 + 11.0 * math.exp((rh - 100.0) / 10.0) + \
             0.18 * (21.1 - temp) * (1.0 - math.exp(-0.115 * rh))

        ew = 0.618 * rh ** 0.753 + 10.0 * math.exp((rh - 100.0) / 10.0) + \
             0.18 * (21.1 - temp) * (1.0 - math.exp(-0.115 * rh))

        if wm > ed:
            ko = 0.424 * (1.0 - (rh / 100.0) ** 1.7) + 0.0694 * wind ** 0.5 * \
                 (1.0 - (rh / 100.0) ** 8.0)
            kd = ko * 0.581 * math.exp(0.0365 * temp)
            wm = ed + (wm - ed) * 10.0 ** (-kd)
        elif wm < ew:
            kl = 0.424 * (1.0 - ((100.0 - rh) / 100.0) ** 1.7) + 0.0694 * wind ** 0.5 * \
                 (1.0 - ((100.0 - rh) / 100.0) ** 8.0)
            kw = kl * 0.581 * math.exp(0.0365 * temp)
            wm = ew - (ew - wm) * 10.0 ** (-kw)

        ffmc = 59.5 * (250.0 - wm) / (147.2 + wm)
        ffmc = max(0.0, min(ffmc, 101.0))

        # ---- DMC ----
        dmc = self._dmc
        if rain > 1.5:
            re = 0.92 * rain - 1.27
            mo = 20.0 + math.exp(5.6348 - dmc / 43.43)
            b = 100.0 / (0.5 + 0.3 * dmc) if dmc <= 33.0 else \
                (14.0 - 1.3 * math.log(dmc)) if dmc <= 65.0 else \
                6.2 * math.log(dmc) - 17.2
            mr = mo + 1000.0 * re / (48.77 + b * re)
            pr = 244.72 - 43.43 * math.log(mr - 20.0)
            dmc = max(pr, 0.0)

        if temp < -1.1:
            temp_eff = 0.0
        else:
            temp_eff = temp

        # Day-length factor (Table 2, Van Wagner 1987)
        Lf = [-1.6, -1.6, -1.6, 0.9, 3.8, 5.8, 6.4, 5.0, 2.4, 0.4, -1.6, -1.6]
        k = 1.894 * (temp_eff + 1.1) * (100.0 - rh) * Lf[month - 1] * 1e-4
        dmc = dmc + 100.0 * k
        dmc = max(dmc, 0.0)

        # ---- DC ----
        dc = self._dc
        if rain > 2.8:
            rd = 0.83 * rain - 1.27
            qo = 800.0 * math.exp(-dc / 400.0)
            qr = qo + 3.937 * rd
            dr = 400.0 * math.log(800.0 / qr)
            dc = max(dr, 0.0)

        if temp < -2.8:
            temp_eff = 0.0
        else:
            temp_eff = temp

        # Potential evapotranspiration day-length factor
        Lm = [-1.6, -1.6, -1.6, 0.9, 3.8, 5.8, 6.4, 5.0, 2.4, 0.4, -1.6, -1.6]
        v = 0.36 * (temp_eff + 2.8) + Lm[month - 1]
        if v < 0:
            v = 0.0
        dc = dc + 0.5 * v
        dc = max(dc, 0.0)

        # ---- ISI ----
        fw = math.exp(0.05039 * wind)
        fm = 147.2 * (101.0 - ffmc) / (59.5 + ffmc)
        ff = 91.9 * math.exp(-0.1386 * fm) * (1.0 + fm ** 5.31 / 49300000.0)
        isi = 0.208 * fw * ff

        # ---- BUI ----
        if dmc <= 0.4 * dc:
            bui = 0.8 * dmc * dc / (dmc + 0.4 * dc)
        else:
            bui = dmc - (1.0 - 0.8 * dc / (dmc + 0.4 * dc)) * \
                  (0.92 + (0.0114 * dmc) ** 1.7)
        bui = max(bui, 0.0)

        # ---- FWI ----
        if bui <= 80.0:
            fd = 0.626 * bui ** 0.809 + 2.0
        else:
            fd = 1000.0 / (25.0 + 108.64 * math.exp(-0.023 * bui))

        b_factor = 0.1 * isi * fd
        if b_factor > 1.0:
            fwi = math.exp(2.72 * (0.434 * math.log(b_factor)) ** 0.647)
        else:
            fwi = b_factor

        # Update state
        self._ffmc = ffmc
        self._dmc = dmc
        self._dc = dc

        # Danger classification
        danger_class, danger_label = _danger_class(fwi)

        return {
            "ffmc": round(ffmc, 1),
            "dmc": round(dmc, 1),
            "dc": round(dc, 1),
            "isi": round(isi, 2),
            "bui": round(bui, 1),
            "fwi": round(fwi, 2),
            "danger_class": danger_class,
            "danger_label": danger_label,
        }


def _danger_class(fwi: float):
    if fwi < 5:
        return 0, "Low"
    elif fwi < 12:
        return 1, "Moderate"
    elif fwi < 18:
        return 2, "High"
    elif fwi < 25:
        return 3, "Very High"
    else:
        return 4, "Extreme"


DANGER_COLORS = {
    "Low": "#22c55e",
    "Moderate": "#eab308",
    "High": "#f97316",
    "Very High": "#ef4444",
    "Extreme": "#9333ea",
}

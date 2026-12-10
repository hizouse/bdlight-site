def pm(S):
    P = S[S.pool == 1]; m = lambda c: P[c].mean(); s = lambda c: P[c].std()
    f3 = lambda v: f'{v:.3f}'.lstrip('0')
    t = {}
    t['index'] = (f"Pool means (SD): decision value {m('dv'):+.2f} ({s('dv'):.2f}), Z-contact {m('zcon'):.1f}% ({s('zcon'):.1f}), squared-up {m('sq'):.1f}% ({s('sq'):.1f}), "
                  f"EV90 {m('ev90'):.1f} ({s('ev90'):.1f}), barrels per batted ball {m('brl'):.1f}% ({s('brl'):.1f}).")
    t['sd'] = f"SD among regulars: H+ {s('H'):.1f}, equal-weight {s('EQ'):.1f}."
    t['n'] = f"n={len(P)}"
    hc = P.heart - P.chase; zo = P.zsw - P.osw
    t['decisions'] = (f"Pool means (SD), 1,000+ pitches: decision value {m('dv'):+.2f} ({s('dv'):.2f}), heart swing% (adj.) {m('heart'):.1f}%, chase {m('chase'):.1f}%, "
                      f"Z-swing {m('zsw'):.1f}%, O-swing {m('osw'):.1f}%, heart &minus; chase {hc.mean():.1f} ({hc.std(ddof=0):.1f}), Z &minus; O {zo.mean():.1f} ({zo.std(ddof=0):.1f}), "
                      f"d-prime {m('dprime'):.2f} ({s('dprime'):.2f}), swing tendency {m('tend'):.2f} ({s('tend'):.2f}).")
    t['contact'] = (f"Pool means (SD), 1,000+ pitches: Z-contact {m('zcon'):.1f}% ({s('zcon'):.1f}), squared-up {m('sq'):.1f}% ({s('sq'):.1f}), "
                    f"O-contact {m('ocon'):.1f}% ({s('ocon'):.1f}), contact% {m('con'):.1f}% ({s('con'):.1f}).")
    t['power'] = (f"Pool means (SD), 1,000+ pitches: avg EV {m('avgev'):.1f} ({s('avgev'):.1f}), max EV {m('maxev'):.1f}, EV90 {m('ev90'):.1f} ({s('ev90'):.1f}), "
                  f"hard-hit {m('hh'):.1f}% ({s('hh'):.1f}), sweet spot {m('sweet'):.1f}% ({s('sweet'):.1f}), barrel/BBE {m('brl'):.1f}% ({s('brl'):.1f}), "
                  f"SLG {f3(m('slg'))}, xSLG {f3(m('xslg'))}, ISO {f3(m('iso'))}, xISO {f3(m('xiso'))}, GB {m('gb'):.1f}%, LD {m('ld'):.1f}%, FB {m('fb'):.1f}%, PU {m('pu'):.1f}%.")
    return t

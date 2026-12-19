"""Profit protection for bot-owned Deriv Demo synthetics. No entry orders."""
import json
import logging
import math
import time

log = logging.getLogger("oracle_pro.synthetic_protection")

# Peak in initial stop distances, fraction of the peak to retain.
TIERS = ((0.10, 0.0), (0.20, 0.30), (0.25, 0.50), (0.75, 0.60),
         (1.25, 0.70), (2.00, 0.75))
ATR_TIERS = ((0.5, 0.25), (1, 0.40), (2, 0.55), (3.5, 0.70), (6, 0.80))


def physical_stop(pos, info, side, price, floor):
    """Clamp to broker spacing and round away from the executable quote."""
    step = info.trade_tick_size or info.point
    gap = max(step, max(info.trade_stops_level, info.trade_freeze_level) * info.point)
    permitted = side * (price - pos.price_open) - gap
    if permitted < -step * 1e-7:
        return None
    goal = pos.price_open + side * min(floor, max(0, permitted))
    units = math.floor(side * goal / step + 1e-7)
    stop = round(side * units * step, info.digits)
    if side * (stop - pos.price_open) < 0 or (pos.sl and side * (stop - pos.sl) <= 0):
        return None
    return stop


class SyntheticGuard:
    def __init__(self, path, magic):
        self.path, self.magic = path, magic
        self.states = {}
        if path.exists():
            try:
                positions = json.loads(path.read_text())["positions"]
                if not isinstance(positions, dict):
                    raise ValueError("invalid position map")
                self.states = positions
            except (OSError, ValueError, KeyError, TypeError):
                log.exception("Proteção sintética | falha ao recuperar picos")
        log.info("Proteção sintética v1 | SL + saída virtual | início 0,10R | alvo de consulta 3s")

    def save(self):
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"positions": self.states}, allow_nan=False))
            tmp.replace(self.path)
        except OSError:
            log.exception("Proteção sintética | falha ao salvar picos, mantendo em memória")

    def prune(self, positions):
        # Never discard a floor on an empty/failed MT5 response.
        if positions:
            tickets = {str(p.ticket) for p in positions}
            if self.states.keys() - tickets:
                self.states = {k: v for k, v in self.states.items() if k in tickets}
                self.save()

    def check(self, pos, tick, info, executor, *, atr=0.0, boom=None):
        """Return True when this cycle is dedicated to a virtual exit."""
        if (pos.magic != self.magic or pos.type not in (0, 1)
                or not pos.symbol.startswith(("Boom ", "Crash ", "Volatility "))
                or not 0 < tick.bid <= tick.ask or not math.isfinite(tick.ask)
                or not -2 <= time.time() - tick.time <= 10 or tick.time < pos.time):
            return False
        side = 1 if pos.type == 0 else -1
        price = tick.bid if side == 1 else tick.ask
        gain = side * (price - pos.price_open)
        key = str(pos.ticket)
        identity = [pos.symbol, pos.time, pos.type, pos.price_open]
        state = self.states.get(key)
        if not state or state["identity"] != identity:
            risk = side * (pos.price_open - pos.sl)
            if not pos.sl or risk <= 0:
                # A stop already at/beyond entry is never loosened on recovery.
                if not pos.sl:
                    log.warning("[%s] #%s sem SL inicial", pos.symbol, key)
                    return False
                risk = max(atr * 1.5, info.point)
            state = dict(identity=identity, risk=risk, atr=atr, peak=0.0, floor=None, exiting=False)
            self.states[key] = state
            self.save()

        old_floor = state["floor"]
        peak = max(state["peak"], gain)
        risk = state["risk"]
        fractions = [lock for threshold, lock in TIERS
                     if peak + info.point * 1e-7 >= threshold * risk]
        if state["atr"] > 0:
            tiers = ATR_TIERS if boom is None else (
                (boom.breakeven_atr_trigger, 0.0),
                (boom.trailing_start_atr, boom.trailing_lock_pct),
            )
            fractions.extend(lock for threshold, lock in tiers if peak >= threshold * state["atr"])
        # Even below the virtual trigger, move to entry as soon as MT5 allows.
        if gain > 0 and physical_stop(pos, info, side, price, 0) is not None:
            fractions.append(0.0)
        floor = old_floor
        if fractions:
            floor = max(old_floor or 0.0, peak * max(fractions))
        if peak != state["peak"] or floor != old_floor:
            state.update(peak=peak, floor=floor)
            self.save()
            if floor is not None and (old_floor is None or (old_floor == 0 and floor > 0)):
                log.info("[%s] BREAKEVEN virtual #%s | pico %.3fR | nível %.*f",
                         pos.symbol, key, peak / risk, info.digits, pos.price_open + side * floor)
        if floor is None:
            return False
        if state["exiting"] or gain <= floor + info.point * 1e-7:
            if not state["exiting"]:
                state["exiting"] = True
                self.save()
            result = executor.close_position(pos.ticket)
            if result.success:
                log.info("[%s] TRAILING virtual #%s | fechado a %.*f | pico %.3fR | piso %.3fR",
                         pos.symbol, key, info.digits, result.price, peak / risk, floor / risk)
                del self.states[key]
                self.save()
            else:
                log.warning("[%s] TRAILING virtual #%s | saída pendente, retorno %s",
                            pos.symbol, key, result.retcode)
            return True
        stop = physical_stop(pos, info, side, price, floor)
        if stop is not None and executor.modify_position(pos.ticket, sl=stop, tp=pos.tp):
            log.info("[%s] BREAKEVEN/TRAILING físico #%s | SL %.*f | pico %.3fR",
                     pos.symbol, key, info.digits, stop, peak / risk)
        return False

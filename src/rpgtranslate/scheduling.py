"""Choose independent batches and tune capacity from accepted rows per wall minute."""

from collections import defaultdict
import heapq


class SceneQueue:
    """Keep every scene in script order, even when one batch contains several.

    A batch becomes ready once the immediately preceding batch for each of its
    scenes has finished, including repairs. Independent later scenes can pass a
    blocked continuation. The coordinator owns the queue, never the workers.
    """

    def __init__(self, scenes, batches):
        self.batches = []
        self.blocked = {}
        self.followers = defaultdict(list)
        self.ready = []
        last = {}
        for number, keys in enumerate(batches):
            self.batches.append(keys)
            groups = scenes.groups(keys)
            required = {last[g] for g in groups if g in last}
            if required:
                self.blocked[number] = len(required)
                for earlier in required:
                    self.followers[earlier].append(number)
            else:
                self.ready.append(number)
            for group in groups:
                last[group] = number

    def take(self):
        number = heapq.heappop(self.ready)
        return number, self.batches[number]

    def finish(self, number):
        for following in self.followers.pop(number, ()):
            self.blocked[following] -= 1
            if not self.blocked[following]:
                del self.blocked[following]
                heapq.heappush(self.ready, following)


class Adaptive:
    """Try one extra slot at a time. Keep it only after two better windows.

    A window spans at least two waves of completions. Use elapsed wall time,
    never the sum of overlapping call durations. Ignore replies started under a
    previous cap when comparing settings. A rejected probe imposes a cooldown.
    """

    def __init__(self, ceiling):
        self.ceiling = ceiling
        self.generation = 0
        self.current = 1
        self.baseline = None
        self.reference = None
        self.reason = (
            "Measuring one request" if ceiling > 1 else "Limited to one request"
        )
        self.cooldown = 0
        self.samples = []
        self._window(None)

    def _window(self, start):
        self.since = start
        self.completed = self.saved = self.sent = 0

    def _set(self, target, reason, cooldown=0):
        self.current = target
        self.reason = reason
        self.cooldown = cooldown
        self.generation += 1
        self.samples.clear()
        self._window(None)

    def pressure(self, reason, *, reset=False):
        self.baseline = self.reference = None
        self._set(1 if reset else max(1, self.current // 2), reason, cooldown=2)

    def start(self, now):
        if self.since is None:
            self.since = now
        return self.generation

    def observe(self, generation, now, sent, saved):
        if self.generation != generation or self.since is None:
            return None
        self.completed += 1
        self.sent += sent
        self.saved += saved
        elapsed = now - self.since
        if self.completed < 2 * self.current or elapsed <= 0:
            return None
        rate = self.saved * 60 / elapsed
        rejected = self.sent - self.saved
        sample = dict(
            requests=self.completed,
            concurrency=self.current,
            saved_per_minute=round(rate, 2),
            rejected=rejected,
        )
        self._window(now)
        if rejected and rejected * 20 >= self.sent:
            self.pressure("Validation failures or retries")
        elif self.cooldown:
            self.cooldown -= 1
        elif self.baseline is not None and rate < 1.05 * self.baseline:
            # The extra slot did not sustain a meaningful gain. Drop it and
            # wait several windows before trying a higher setting again.
            self.reference, self.baseline = self.baseline, None
            self._set(self.current - 1, "No sustained speed gain", cooldown=6)
        else:
            self.samples.append(rate)
            if len(self.samples) >= 2:
                low, high = min(self.samples), max(self.samples)
                self.samples.clear()
                if self.current > 1 and self.reference and high < self.reference * 0.75:
                    self.pressure("Saved lines per minute fell")
                elif low > 0 and high <= 1.5 * low:
                    self.reference = (low + high) / 2
                    self.baseline = None
                    if self.current < self.ceiling:
                        self.baseline = self.reference
                        self._set(self.current + 1, "Testing an extra request")
                    else:
                        self.reason = "At the configured limit"
                else:
                    self.reason = "Waiting for a stable speed"
        return sample

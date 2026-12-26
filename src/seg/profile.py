"""Describe each cluster in the original units and name it from its values."""


def profile(table, labels):
    t = table.assign(cluster=labels)
    out = t.groupby("cluster").agg(customers=("monetary", "size"), recency_days=("recency_days", "median"),
                                   frequency=("frequency", "median"), monetary=("monetary", "median"))
    overall = table.median()

    def name(r):
        recent = "Recent" if r.recency_days <= overall.recency_days else "Lapsed"
        often = "repeat" if r.frequency > overall.frequency else "occasional"
        spend = "high-spend" if r.monetary > overall.monetary else "low-spend"
        return f"{recent}, {often}, {spend}"

    out.insert(0, "name", out.apply(name, axis=1))
    # two clusters can fall on the same side of every median; number them by spend so each name is unique
    twin = out["name"].duplicated(keep=False)
    if twin.any():
        tier = out[twin].groupby("name")["monetary"].rank(ascending=False, method="first").astype(int)
        out.loc[twin, "name"] += " (tier " + tier.astype(str) + ")"
    return out.reset_index()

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
    return out.reset_index()

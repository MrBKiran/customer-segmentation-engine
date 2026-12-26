// Place a customer in the nearest segment centre, using the scaling from src/seg/export.py
const Seg = (() => {
  function nearest(snapshot, recency, frequency, monetary) {
    const z = [recency, frequency, monetary].map((v, i) => (Math.log1p(v) - snapshot.mean[i]) / snapshot.scale[i]);
    const distance = snapshot.segments.map((s) => s.centre.reduce((sum, c, i) => sum + (c - z[i]) ** 2, 0));
    return distance.indexOf(Math.min(...distance));
  }
  return { nearest };
})();
if (typeof module !== "undefined") module.exports = Seg;

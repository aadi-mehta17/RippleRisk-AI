export const evaluationVersions = [
  { name: 'v0.2', label: 'Updated example', train: 'Jan 2022 – Dec 2023', positive: [4, 8, 16, 29, 43], negative: [93, 63, 24, 15, 5] },
  { name: 'v0.1', label: 'Baseline example', train: 'Jan 2022 – Jun 2023', positive: [7, 13, 23, 26, 31], negative: [75, 58, 33, 23, 11] },
] as const
export const evaluationScores = [.1, .3, .5, .7, .9]
export const evaluationWindow = 'Jan 2024 – Jun 2024'

export function evaluate(version: typeof evaluationVersions[number], cutoff: number) {
  const scores = evaluationScores
  const sum = (values: readonly number[]) => values.reduce((a, b) => a + b, 0)
  const positives = sum(version.positive), negatives = sum(version.negative)
  const tp = sum(version.positive.filter((_, i) => scores[i] >= cutoff)), fp = sum(version.negative.filter((_, i) => scores[i] >= cutoff))
  const fn = positives - tp, tn = negatives - fp
  let prAuc = 0, rocAuc = 0, cumulativePos = 0, cumulativeNeg = 0
  const pr = [{ recall: 0, precision: 1, cutoff: 1 }]
  for (let i = scores.length - 1; i >= 0; i--) {
    cumulativePos += version.positive[i]; cumulativeNeg += version.negative[i]
    const precision = cumulativePos / (cumulativePos + cumulativeNeg)
    prAuc += version.positive[i] / positives * precision
    rocAuc += version.positive[i] * (negatives - cumulativeNeg + version.negative[i] / 2) / (positives * negatives)
    pr.push({ recall: cumulativePos / positives, precision, cutoff: scores[i] })
  }
  const brier = scores.reduce((sum, score, i) => sum + version.positive[i] * (1 - score) ** 2 + version.negative[i] * score ** 2, 0) / (positives + negatives)
  return { positives, negatives, tp, fp, fn, tn, pr, brier, rocAuc, values: [tp + fp ? tp / (tp + fp) : 0, tp / positives, 2 * tp / (2 * tp + fp + fn), prAuc] }
}

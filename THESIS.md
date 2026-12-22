# Investment thesis

**The world is already multipolar: real competition, but deep dependence through trade.
The winners will balance self-reliance where security matters with openness where trade
creates growth.**

The way I see it, the world is already multipolar. It's not one superpower anymore, and
it's not a clean split into two blocs either. There's real competition between the US and
China, especially in technology, but there's also deep cooperation and dependence through
trade.

AI is a good example. When the US restricted chip exports, China started building its
own, and it's catching up fast. But at the same time, Christine Lagarde made a point at the
DealBook Summit that stuck with me: citing The Economist, she described how an Nvidia rack
server passes through six countries before it reaches the US. That only works because of
trust between countries, even rivals.

So I don't think the question is who wins between the US and China. I think the countries
and companies that succeed will be the ones that can balance both: self-reliance where
security matters, and openness where trade creates growth. You see it in the Gulf, in
Southeast Asia, and in companies that act as bridges, the ones that can sell to all sides.

That's the lens I bring to research: when I look at a company, I ask how exposed it is to
that split, and whether it's positioned to benefit from working with both sides.

## How the tool measures it

The multipolar pillar (`src/pillars/multipolar.py`, settings in `config/blocs.yaml`):

| Part | Weight | Measures |
|---|---|---|
| Openness | 40% | How evenly revenue is spread across blocs (1 - HHI) |
| Bridge | 30% | Revenue from *both* sides of the US-China split (or, at half credit, both Europe and China for companies based there), plus revenue from connectors (Gulf, India, Southeast Asia, Brazil) |
| Self-reliance | 30% | Strategic sectors only: share of revenue in the home bloc (a proxy until segment asset data is added) |
| Penalty | -- | Strategic sector where the rival bloc is a bigger market than home: cooperation that policy could cut off. US-China, plus Europe-China at half size |

The US and China are the two main "sides." Europe and China are a second, lighter pair. US allies like Japan, Korea and Australia are
treated as neutral, not as US-side.

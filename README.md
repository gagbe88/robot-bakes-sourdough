# Flour Dusted Robot with a Lopsided Loaf

A very small kitchen robot stands in a warm bakery, dusted white with flour from hat to toes, holding up the sourdough loaf it just baked. The loaf is hopelessly crooked and the robot could not be prouder. This is an entry for the make.fun contest `u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef`.

[![make.fun contest](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![contest rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/gagbe88/robot-bakes-sourdough/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![contest reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/gagbe88/robot-bakes-sourdough/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

## The picture

One square PNG, 1024 by 1024 pixels, under one MiB. The robot wears a baker hat, has flour on its face, and cradles a loaf that leans badly to one side with three score marks on top. Two crumbs are already falling.

## Running it

```
python3 main.py
```

The script writes `/output/entry.png` and falls back to `output/entry.png` if that folder cannot be written. It uses only the Python standard library. Every shape, gradient, outline and soft shadow is drawn by the script itself, and the PNG is encoded by hand with zlib and struct, so nothing needs to be installed.

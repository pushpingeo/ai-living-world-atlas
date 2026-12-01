# Configuration record

Two kinds of file live here, and they do not agree. Read this first.

`resolved_settings.json` is **authoritative**. Every value in it was read back
out of the artifacts this release was built from: the trained model files, the
feature manifests, and the training histories. It records what actually ran.

The `*.yaml` files are the repository's **default configuration templates**.
They are included because they document the shape of the configuration and the
reasoning behind several parameter choices, but the release overrode some of
their values, and in two places they describe a build that did not happen:

* `tracks/dl.yaml` declares 100 epochs, batch size 8, an active discriminator
  and fourteen input channels. Track C actually trained for 30 epochs on nine
  input channels with the adversarial term disabled.
* `tracks/ml.yaml` lists `majority_class` (ESA WorldCover) as a headline
  feature. It was retired for this release; the boosters carry fifteen
  features without it. The same file calls `country_code` "not yet
  implemented" when it is one of the fifteen.

Where the two disagree, `resolved_settings.json` is correct.

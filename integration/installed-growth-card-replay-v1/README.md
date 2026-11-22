# Optional 1180 settlement growth-card replay

Reproduce the two original growth-tier cards already installed on the MSI in a disposable source slice. The selected-source manifest and default assembled source remain unchanged. No proprietary model or texture is included.

From this directory, run:

```sh
python -B replay.py --repo /path/to/Deus-Lo-Vult --packet REPLAY.json
```

The review reads exact Git objects from 574bb82235a4d7530088dac36e373f5694c9d03f and checks the Mesoamerican large-town and Middle Eastern castle card assignments. It preserves the Native Indian route. The replay verifies 33 selectors and 11 cards, runs the offline tests, checks exact rollback, and removes the temporary review slice. Native rendering is not tested.

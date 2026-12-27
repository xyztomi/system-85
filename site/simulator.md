# Simulator quickstart

The simulator runs the menu code on your computer and saves screenshots. Camera functions use stand-ins.
You can follow this guide without connecting a camera, loading firmware or preparing a card.

## Render a preview

Use a C compiler, Make and Python 3.11 or newer. From the repository root, run

```sh
make screenshot
```

Find the 15 PPM frames in `developer/out/screens/`. Open **About** to see the SYSTEM 85 build and the original project credit. The startup indicator shows progress dots followed by **Ready**.

![SYSTEM 85 About screen](assets/screens/about.webp)

![Film shelf in the simulator](assets/screens/film-shelf.webp)

## Try the controls

| In the menu | Action | Result |
| --- | --- | --- |
| Home | Press **SET** on Film | Browse the shelf |
| Home, starting on Film | Press **Right** then **SET** | Open Live LUT |
| Home, starting on Film | Press **Down** then **SET** | Open Fine-tune |
| Home, starting on Film | Press **Down** twice then **SET** | Open Interface and read help on the selected row |
| Film shelf | Press **Fn1** or tap the star | Add or remove a film in **FAV** |
| Film shelf | Load a film with **SET** | Move it to the front of **RECENT** |
| Film shelf | Try a film live with **DISP** | Preview without changing history |
| Live LUT | Press **PLAY** or tap the star | Add or remove a LUT in **Favourites** |

## Check the behaviour

Run `make test-films` for scripted film interactions, including simulated restarts.
Run `make visual` to include Live LUT checks and compare the standard frames.

For custom key presses and taps, see the [simulator command reference](../developer/DEVELOPERS.md#4-the-pc-simulator).

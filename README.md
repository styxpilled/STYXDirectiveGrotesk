# STYX Directive Grotesk

Generic grotesque.

Variable weights 400-900, `opsz` axis from 12 to 28 (default). "Widths" has
`wdth`, which goes from Condensed to Extended, with no `opsz`.

![STYX Directive Grotesk](specimen/STYXDirectiveGrotesk.png)

## Install

```sh
npm install @styxtype/directive-grotesk
```

```js
import "@styxtype/directive-grotesk";
import "@styxtype/directive-grotesk/widths";
import "@styxtype/directive-grotesk/static";
```

```css
font-family: "STYX Directive Grotesk";
font-family: "STYX Directive Grotesk Widths";
```

Static also has "STYX Directive Grotesk Text", "Condensed" and "Extended".

## Build

```sh
pip install -r requirements.txt
python scripts/build.py
```

## License

SIL Open Font License 1.1, see `OFL.txt`.

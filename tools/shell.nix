# Everything the benchmark and the checks need: nix-shell tools/ --run "python tools/bench.py"
{ pkgs ? import <nixpkgs> { } }:
pkgs.mkShell {
  packages = [ (pkgs.python3.withPackages (p: [ p.playwright p.numpy p.pillow p.scipy ])) ];
  shellHook = ''export CHROMIUM=''${CHROMIUM:-$(command -v chromium || echo ${pkgs.chromium}/bin/chromium)}'';
}

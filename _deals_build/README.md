# Property search front page (watchcityanalytics.com/deals)

`deals/index.html` is generated. Don't edit it by hand: edit `template.html` (look and layout) or `build.py` (what is pulled from the dashboards), then rebuild.

It does no research. Each Thursday, after the weekly runs update the six dashboards, the refresh task saves each dashboard's current HTML and runs:

    python3 _deals_build/build.py bmf=bmf.html bres=bres.html bcom=bcom.html mres=mres.html mmf=mmf.html mcom=mcom.html

GitHub Pages ignores folders that start with an underscore, so this folder is never served.

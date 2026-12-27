#!/usr/bin/env python3
"""Builds every page of the NRV Directory from data/sample-data.json.

    python3 tools/build_pages.py

Writes (all paths relative to the repo root):
  index.html                       landing page (all listings pre-rendered)
  giles/index.html, pulaski/, montgomery/, floyd/, radford/, tazewell/, bland/, mercer-wv/, monroe-wv/, summers-wv/
                                   one page per county, with that county's 12 category tiles and
                                   its listings pre-rendered as plain HTML (search engines see them);
                                   js/app.js then layers the live ZIP/keyword search on top
  listing/<slug>.html              one page per listing (design B)
  closed/index.html                Permanently Closed Businesses, from data/closed-businesses.json
  sitemap.xml, robots.txt

Standard library only; written for Python 3.6 and newer. Re-run it after editing the data file.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://nrvdirectory.com"
PLACEHOLDER = "img/placeholder-nrv-business.svg"
PLACEHOLDER_THUMB = "img/placeholder-nrv-business-thumb.svg"
PLACEHOLDER_ALT = "NRV Business: no photo yet"
PRIVATE_FIELDS = ("note", "web_presence", "web_presence_note")   # internal; kept in the private store outside the repo
NOINDEX = False   # True adds a noindex meta tag to every generated page (the static pitch pages always stay noindex)

# slug -> page details. "county" must match the "county" field in the data.
LOCALITIES = [
    {"slug": "giles", "county": "Giles", "state": "VA", "name": "Giles County", "full": "Giles County, Virginia",
     "towns": "Pearisburg, Narrows, Pembroke, Rich Creek, and Ripplemead",
     "title": "Giles County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Giles County, Virginia, including Pearisburg, Narrows, Pembroke, and Rich Creek. Enter a ZIP code to see what is closest."},
    {"slug": "pulaski", "county": "Pulaski", "state": "VA", "name": "Pulaski County", "full": "Pulaski County, Virginia",
     "towns": "the Town of Pulaski, Dublin, and the surrounding county",
     "title": "Pulaski County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Pulaski County, Virginia, including Pulaski and Dublin. Enter a ZIP code to see what is closest."},
    {"slug": "montgomery", "county": "Montgomery", "state": "VA", "name": "Montgomery County", "full": "Montgomery County, Virginia",
     "towns": "Blacksburg, Christiansburg, and the surrounding county",
     "title": "Montgomery County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Montgomery County, Virginia, including Blacksburg and Christiansburg. Enter a ZIP code to see what is closest."},
    {"slug": "floyd", "county": "Floyd", "state": "VA", "name": "Floyd County", "full": "Floyd County, Virginia",
     "towns": "the Town of Floyd and the surrounding county",
     "title": "Floyd County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, farms, and public services in Floyd County, Virginia. Enter a ZIP code to see what is closest."},
    {"slug": "radford", "county": "Radford", "state": "VA", "name": "City of Radford", "full": "City of Radford, Virginia",
     "towns": "the independent city of Radford",
     "title": "City of Radford, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in the City of Radford, Virginia. Enter a ZIP code to see what is closest."},
    {"slug": "tazewell", "county": "Tazewell", "state": "VA", "name": "Tazewell County", "full": "Tazewell County, Virginia",
     "towns": "Tazewell, North Tazewell, Bluefield, Richlands, Cedar Bluff, and the surrounding county",
     "title": "Tazewell County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Tazewell County, Virginia, including Tazewell, North Tazewell, Bluefield, and Richlands. Enter a ZIP code to see what is closest."},
    {"slug": "bland", "county": "Bland", "state": "VA", "name": "Bland County", "full": "Bland County, Virginia",
     "towns": "Bland, Bastian, Rocky Gap, Ceres, and the surrounding county",
     "title": "Bland County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Bland County, Virginia, including Bland, Bastian, Rocky Gap, and Ceres. Enter a ZIP code to see what is closest."},
    {"slug": "mercer-wv", "county": "Mercer", "state": "WV", "name": "Mercer County, WV", "full": "Mercer County, West Virginia",
     "towns": "Bluefield, Princeton, Athens, and the surrounding county",
     "title": "Mercer County, WV Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Mercer County, West Virginia, including Bluefield, Princeton, and Athens. Enter a ZIP code to see what is closest."},
    {"slug": "monroe-wv", "county": "Monroe", "state": "WV", "name": "Monroe County, WV", "full": "Monroe County, West Virginia",
     "towns": "Union, Peterstown, Lindside, and the surrounding county",
     "title": "Monroe County, WV Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, farms, and public services in Monroe County, West Virginia, including Union, Peterstown, and Lindside. Enter a ZIP code to see what is closest."},
    {"slug": "summers-wv", "county": "Summers", "state": "WV", "name": "Summers County, WV", "full": "Summers County, West Virginia",
     "towns": "Hinton, Pipestem, Talcott, Jumping Branch, and the surrounding county",
     "title": "Summers County, WV Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Summers County, West Virginia, including Hinton, Pipestem, Talcott, and Jumping Branch. Enter a ZIP code to see what is closest."},
]
HOME_TITLE = "NRV Directory | Businesses, artists, and resources in the New River Valley"
HOME_META = ("Find local businesses, artists, parks, and public services in Giles, Pulaski, Montgomery, Floyd, Tazewell, and Bland counties "
             "and the city of Radford, Virginia, plus Mercer, Monroe, and Summers counties, West Virginia. Enter a ZIP code to see the closest.")
HOME_TAG = ("Businesses, artists, and resources in Giles, Pulaski, Montgomery, Floyd, Tazewell, and Bland counties and the city of Radford, Virginia, "
            "and in Mercer, Monroe, and Summers counties, West Virginia.")

LOGO_SVG = '''<svg class="logo" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 392 130" role="img" aria-label="NRV Directory">
<title>NRV Directory</title>
<g transform="translate(6.000 5.000) scale(1.00000)">
<defs><clipPath id="emb"><circle cx="60" cy="60" r="53.5"/></clipPath><linearGradient id="embsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6eff4"/><stop offset="1" stop-color="#f7faf8"/></linearGradient><linearGradient id="embriv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b8fb0"/><stop offset="1" stop-color="#2f627f"/></linearGradient></defs>
<circle cx="60" cy="60" r="58" fill="#f7faf8" stroke="#3d5a3a" stroke-width="4"/>
<circle cx="60" cy="60" r="54.6" fill="none" stroke="#2f627f" stroke-width="1.1"/>
<g clip-path="url(#emb)">
<rect x="0" y="0" width="120" height="120" fill="url(#embsky)"/>
<path d="M2 66 C12 60 18 50 27 52 C34 53 38 44 45 46 C52 48 56 58 64 55 C72 52 78 40 86 43 C94 46 100 56 118 52 L118 120 L2 120 Z" fill="#8fae93"/>
<path d="M2 76 C10 70 16 60 24 62 C31 64 36 55 43 58 C49 60.5 52 67 57 70 C60 71.8 63 71.8 66 70 C71 67 76 53 85 55 C93 58 101 68 118 64 L118 120 L2 120 Z" fill="#5f7f5a"/>
<path d="M2 88 C9 82 14 72 22 74 C29 76 34 68 40 71 C45 73.5 50 70 57.5 70.5 C57.5 75.5 61.0 79.0 59.5 83.5 C58.0 88.0 48.0 89.0 44.0 94.0 C40.0 99.0 42.5 104.5 45.5 110.0 C47.0 113.0 46.5 117.0 45.0 122.0 L2 122 Z" fill="#3d5a3a"/>
<path d="M65.5 70.5 C72 68 77 66 86 69 C94 70 99 78 106 76 C111 74.5 114 76 118 75 L118 122 L62.5 122 C64.0 118.0 65.5 114.5 64.5 111.0 C63.0 105.5 52.0 104.0 53.5 97.5 C55.0 91.0 67.0 90.0 68.5 84.5 C70.0 79.0 66.0 76.0 65.5 70.5 Z" fill="#3d5a3a"/>
<path d="M57.5 70.5 C57.5 75.5 61.0 79.0 59.5 83.5 C58.0 88.0 48.0 89.0 44.0 94.0 C40.0 99.0 42.5 104.5 45.5 110.0 C47.0 113.0 46.5 117.0 45.0 122.0 L62.5 122 C64.0 118.0 65.5 114.5 64.5 111.0 C63.0 105.5 52.0 104.0 53.5 97.5 C55.0 91.0 67.0 90.0 68.5 84.5 C70.0 79.0 66.0 76.0 65.5 70.5 Z" fill="url(#embriv)"/>
<path d="M62 75 C64 78.5 65.5 80.5 64.5 84 C63.5 87.5 55 89.5 52 93.5" fill="none" stroke="#cfe3ef" stroke-width="1.3" stroke-linecap="round" opacity=".9"/>
<path d="M49 100 C48.5 104 54 106 56.5 109.5" fill="none" stroke="#cfe3ef" stroke-width="1.6" stroke-linecap="round" opacity=".85"/>
</g></g>
<g fill="#1f2724"><path transform="translate(146.00 71.75) scale(0.07000 -0.07000)" d="M616 650Q638 650 668.5 651.5Q699 653 731 653Q760 653 760 642Q760 628 727 622Q690 615 677.5 604.0Q665 593 664 568Q662 520 662 8Q662 -17 641 -17Q630 -17 606.0 -0.5Q582 16 560 46Q533 83 204 484Q191 500 183 500Q174 500 174 479Q169 231 169 104Q169 36 233 24Q266 18 266 6Q266 -5 237.0 -5.0Q208 -5 183.5 -2.5Q159 0 143.0 0.0Q127 0 104.0 -2.5Q81 -5 52.0 -5.0Q23 -5 23 6Q23 16 56 25Q107 39 114 107Q132 276 132 507Q132 556 107.5 580.0Q83 604 33 620Q2 630 2.0 644.0Q2 658 25 658Q56 657 97.5 655.0Q139 653 179 653Q190 653 203 636Q216 618 390.5 398.5Q565 179 584 156Q601 136 609 136Q618 136 619 157Q621 221 621 477V564Q620 582 600.5 599.0Q581 616 563 619Q530 625 530 639Q530 650 559 650Z"/><path transform="translate(202.90 71.75) scale(0.07000 -0.07000)" d="M385 325Q378 322 385 312Q430 244 447.5 218.5Q465 193 504.5 145.5Q544 98 588 58Q612 37 637.0 31.0Q662 25 703 25Q718 25 718 14Q718 -5 691.5 -13.0Q665 -21 637 -21Q543 -21 499 33Q494 39 472.0 65.5Q450 92 442.5 101.5Q435 111 417.5 135.0Q400 159 383.5 184.0Q367 209 347 241Q332 266 304 280Q268 297 225 302Q217 303 213.5 297.5Q210 292 210 282V110Q210 36 277 24Q310 18 310 6Q310 -5 281.0 -5.0Q252 -5 226.0 -1.5Q200 2 183 2Q158 2 119.0 -1.5Q80 -5 53 -5Q24 -5 24 6Q24 18 57 24Q96 31 113.0 47.5Q130 64 130 100V522Q130 570 117.5 593.0Q105 616 69 622Q36 628 36 642Q36 653 65.0 653.0Q94 653 119.0 652.5Q144 652 163 652Q180 652 213.0 654.5Q246 657 278 657Q503 657 503 493Q503 385 385 325ZM413 477Q413 547 384.5 587.0Q356 627 278 627Q240 627 227.5 613.0Q215 599 214 573Q210 476 210 364Q210 341 222.0 335.0Q234 329 263 329Q330 329 371.5 373.0Q413 417 413 477Z"/><path transform="translate(255.81 71.75) scale(0.07000 -0.07000)" d="M649 653Q678 653 678 642Q678 629 645 622Q611 614 585.5 589.5Q560 565 547 535L359 79Q358 77 354.0 64.5Q350 52 345.5 40.0Q341 28 336.0 14.5Q331 1 325.5 -7.0Q320 -15 316 -15Q311 -15 286 56L103 547Q81 606 33 620Q0 630 0 642Q0 653 29 653Q43 653 84.5 651.5Q126 650 151 650Q173 650 209.5 651.0Q246 652 253 652Q282 652 282 641Q282 627 249 621Q225 616 205.5 604.5Q186 593 186 580Q186 560 195 533L322 197Q332 169 340 169Q346 169 358 197L499 547Q507 563 507 579Q507 600 440 620Q407 629 407.0 640.0Q407 651 436 651Q448 651 481.0 650.5Q514 650 535.0 650.0Q556 650 597.0 651.5Q638 653 649 653Z"/></g>
<g fill="#3d5a3a"><path transform="translate(149.00 103.75) scale(0.02700 -0.02700)" d="M209 121Q209 92 221.0 72.5Q233 53 256.5 44.0Q280 35 303.5 31.5Q327 28 359 28Q476 28 550.0 111.0Q624 194 624 325Q624 462 539.5 545.0Q455 628 345 628Q313 628 297.0 627.5Q281 627 260.5 624.0Q240 621 231.0 614.5Q222 608 215.5 596.5Q209 585 209 567ZM371 -7Q368 -7 289.0 -3.5Q210 0 163 0Q145 0 115.5 -2.5Q86 -5 58 -5Q29 -5 29 6Q29 18 62 24Q100 31 114.5 47.0Q129 63 129 99V549Q129 584 114.5 599.5Q100 615 62 622Q29 628 29 642Q29 653 58.0 653.0Q87 653 115.0 652.0Q143 651 162 651H169Q192 651 260.0 655.0Q328 659 340 659Q533 659 626.0 571.0Q719 483 719 342Q719 198 616.5 95.5Q514 -7 371 -7Z"/><path transform="translate(177.86 103.75) scale(0.02700 -0.02700)" d="M130 550Q130 585 115.5 600.0Q101 615 63 622Q30 628 30 642Q30 653 59 653Q87 653 120.5 651.5Q154 650 176 650Q196 650 226.5 651.5Q257 653 285 653Q314 653 314 642Q314 628 281 622Q242 615 226.0 599.5Q210 584 210 550V98Q210 64 229.5 47.5Q249 31 289 24Q322 18 322 6Q322 -5 293 -5Q265 -5 231.5 -2.5Q198 0 176 0Q152 0 114.0 -2.5Q76 -5 48 -5Q19 -5 19 6Q19 18 52 24Q92 31 111.0 47.5Q130 64 130 98Z"/><path transform="translate(195.54 103.75) scale(0.02700 -0.02700)" d="M385 325Q378 322 385 312Q430 244 447.5 218.5Q465 193 504.5 145.5Q544 98 588 58Q612 37 637.0 31.0Q662 25 703 25Q718 25 718 14Q718 -5 691.5 -13.0Q665 -21 637 -21Q543 -21 499 33Q494 39 472.0 65.5Q450 92 442.5 101.5Q435 111 417.5 135.0Q400 159 383.5 184.0Q367 209 347 241Q332 266 304 280Q268 297 225 302Q217 303 213.5 297.5Q210 292 210 282V110Q210 36 277 24Q310 18 310 6Q310 -5 281.0 -5.0Q252 -5 226.0 -1.5Q200 2 183 2Q158 2 119.0 -1.5Q80 -5 53 -5Q24 -5 24 6Q24 18 57 24Q96 31 113.0 47.5Q130 64 130 100V522Q130 570 117.5 593.0Q105 616 69 622Q36 628 36 642Q36 653 65.0 653.0Q94 653 119.0 652.5Q144 652 163 652Q180 652 213.0 654.5Q246 657 278 657Q503 657 503 493Q503 385 385 325ZM413 477Q413 547 384.5 587.0Q356 627 278 627Q240 627 227.5 613.0Q215 599 214 573Q210 476 210 364Q210 341 222.0 335.0Q234 329 263 329Q330 329 371.5 373.0Q413 417 413 477Z"/><path transform="translate(223.29 103.75) scale(0.02700 -0.02700)" d="M210 102Q210 65 225.5 50.0Q241 35 276 35H380Q433 35 456 53Q475 68 498 116Q504 127 512 126Q525 124 525 115Q525 75 508 12Q504 -5 494 -5Q426 -5 320.0 -2.0Q214 1 167 1Q146 1 113.0 -2.0Q80 -5 52 -5Q23 -5 23 6Q23 18 56 24Q95 31 112.5 47.5Q130 64 130 99V549Q130 584 115.5 599.5Q101 615 63 622Q30 628 30 642Q30 653 59 653Q97 653 149.5 651.5Q202 650 236 650Q276 650 329.0 651.0Q382 652 419.0 652.5Q456 653 458 653Q475 653 476 644Q491 563 491 541Q491 526 477 526Q469 526 466 536Q451 583 444 591Q420 618 377 618H246Q236 618 223.0 608.5Q210 599 210 586V374Q210 365 215.5 358.5Q221 352 228 352H324Q368 352 385 391Q387 395 393.5 401.5Q400 408 403 408Q407 408 411.5 403.5Q416 399 416 392Q416 388 414.5 367.0Q413 346 413 337Q413 326 414.0 299.0Q415 272 415 269Q415 252 406 252Q390 252 383 275Q368 320 337 320H244Q225 320 217.5 315.0Q210 310 210 294Z"/><path transform="translate(246.23 103.75) scale(0.02700 -0.02700)" d="M586 137Q589 142 594.0 145.5Q599 149 604.5 152.0Q610 155 611.0 156.0Q612 157 613 157Q620 157 620 138Q620 136 619.5 133.5Q619 131 619 130Q608 59 586 26Q582 19 537 5Q473 -15 369 -15Q234 -15 140.0 85.0Q46 185 46 323Q46 466 154.0 564.5Q262 663 410 663Q480 663 516.0 651.0Q552 639 592 633Q603 632 605 603Q612 549 613 494Q614 486 611.5 478.0Q609 470 602 471Q582 473 576 508Q570 554 541 581Q490 632 394 632Q287 632 216.5 546.5Q146 461 146 347Q146 264 176.0 189.0Q206 114 265.5 65.0Q325 16 400 16Q524 16 586 137Z"/><path transform="translate(272.01 103.75) scale(0.02700 -0.02700)" d="M376 102Q376 38 455 24Q488 18 488 6Q488 -5 459 -5Q431 -5 397.5 -2.5Q364 0 342 0Q318 0 280.0 -2.5Q242 -5 214 -5Q185 -5 185 6Q185 18 218 24Q257 31 276.5 49.0Q296 67 296 102V557Q296 597 278 600Q259 604 204 604H157Q131 604 108.0 594.0Q85 584 75 565Q69 553 56.5 540.0Q44 527 34 527Q27 527 27 540Q27 550 32 560Q54 606 63 671Q66 694 80 694Q88 694 105 662Q116 642 175 642H556Q594 642 614 656Q621 661 631.5 671.0Q642 681 649.5 686.5Q657 692 664.0 692.0Q671 692 671 669Q671 667 670.5 664.0Q670 661 670 660Q654 594 654 561V549Q654 539 649.5 528.0Q645 517 638 517Q627 517 619 558Q611 604 527 604H432Q394 604 385.0 596.5Q376 589 376 558Z"/><path transform="translate(298.60 103.75) scale(0.02700 -0.02700)" d="M45 320Q45 413 83.5 489.5Q122 566 202.0 615.0Q282 664 390 664Q524 664 621.0 571.5Q718 479 718 335Q718 267 696.0 204.5Q674 142 632.5 93.0Q591 44 526.0 15.0Q461 -14 382 -14Q247 -14 146.0 83.0Q45 180 45 320ZM375 625Q269 625 205.5 543.0Q142 461 142 350Q142 218 214.5 121.5Q287 25 395 25Q505 25 563.0 99.5Q621 174 621 305Q621 451 557.0 538.0Q493 625 375 625Z"/><path transform="translate(327.70 103.75) scale(0.02700 -0.02700)" d="M385 325Q378 322 385 312Q430 244 447.5 218.5Q465 193 504.5 145.5Q544 98 588 58Q612 37 637.0 31.0Q662 25 703 25Q718 25 718 14Q718 -5 691.5 -13.0Q665 -21 637 -21Q543 -21 499 33Q494 39 472.0 65.5Q450 92 442.5 101.5Q435 111 417.5 135.0Q400 159 383.5 184.0Q367 209 347 241Q332 266 304 280Q268 297 225 302Q217 303 213.5 297.5Q210 292 210 282V110Q210 36 277 24Q310 18 310 6Q310 -5 281.0 -5.0Q252 -5 226.0 -1.5Q200 2 183 2Q158 2 119.0 -1.5Q80 -5 53 -5Q24 -5 24 6Q24 18 57 24Q96 31 113.0 47.5Q130 64 130 100V522Q130 570 117.5 593.0Q105 616 69 622Q36 628 36 642Q36 653 65.0 653.0Q94 653 119.0 652.5Q144 652 163 652Q180 652 213.0 654.5Q246 657 278 657Q503 657 503 493Q503 385 385 325ZM413 477Q413 547 384.5 587.0Q356 627 278 627Q240 627 227.5 613.0Q215 599 214 573Q210 476 210 364Q210 341 222.0 335.0Q234 329 263 329Q330 329 371.5 373.0Q413 417 413 477Z"/><path transform="translate(355.46 103.75) scale(0.02700 -0.02700)" d="M264 108V256Q264 285 239 330L122 522Q67 610 33 620Q0 630 0 642Q0 653 29 653Q42 653 81.5 651.5Q121 650 146 650Q163 650 190.0 651.0Q217 652 226 652Q255 652 255 641Q255 628 222 621Q190 613 190 596Q190 583 203 560L295 395Q317 357 323 357Q332 357 356 395Q393 451 440 534Q458 564 458 585Q458 614 417 620Q406 622 395.0 628.0Q384 634 384 640Q384 651 413 651Q428 651 451.0 650.5Q474 650 488 650Q511 650 547.0 651.5Q583 653 592 653Q621 653 621 642Q621 632 568 617Q544 610 527.5 592.0Q511 574 480 526Q421 435 369 346Q351 315 347.5 301.0Q344 287 344 256V108Q344 74 364.5 52.5Q385 31 423 24Q456 18 456 6Q456 -5 427 -5Q399 -5 365.5 -2.5Q332 0 310 0Q286 0 247.5 -2.5Q209 -5 182 -5Q153 -5 153 6Q153 18 186 24Q264 38 264 108Z"/></g>
</svg>'''

WAVY = ('<svg class="wavy" viewBox="0 0 900 14" preserveAspectRatio="none" aria-hidden="true"><path d="M0 7 C45 0 70 14 112 7 '
        'S180 0 225 7 S292 14 337 7 S405 0 450 7 S517 14 562 7 S630 0 675 7 S742 14 787 7 S855 0 900 7" fill="none" stroke="#2f6f9f" stroke-width="2.5"/></svg>')

CAT = {}   # id -> category dict, filled by main()


def esc(s):
    return html.escape(str(s), quote=True)


def write(rel, text):
    path = os.path.join(ROOT, rel)
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def county_label(l):
    if l["county"] == "Radford":
        return "City of Radford, " + l.get("state", "VA")
    c = "City of Radford" if l["county"] == "Radford" else l["county"] + " County"
    return "%s, %s" % (c, l.get("state", "VA"))


def place(l):
    """'Pearisburg, Giles County, VA'; for the city of Radford just 'Radford, VA'."""
    if l["county"] == "Radford" and l["town"] == "Radford":
        return "Radford, " + l.get("state", "VA")
    return "%s, %s" % (l["town"], county_label(l))


def is_real(l):
    return l.get("status") == "real"


def has_sample(listings):
    return any(not is_real(l) for l in listings)


def is_sample(listings):
    return bool(listings) and all(l.get("status") == "sample" for l in listings)


def icon(cid, size=22):
    c = CAT[cid]
    return ('<span class="cat-dot" style="background:%s"><svg viewBox="0 0 24 24" width="%d" height="%d" fill="none" stroke="#fff" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg></span>') % (c["color"], size, size, c["icon"])


def robots_meta():
    return '<meta name="robots" content="noindex"><!-- set NOINDEX = False in tools/build_pages.py to allow indexing -->\n' if NOINDEX else ""


# ---------------------------------------------------------------- shared page pieces
def locales_nav(base, current=None):
    items = []
    for loc in LOCALITIES:
        if loc["slug"] == current:
            items.append('<li><span aria-current="page">%s</span></li>' % esc(loc["county"]))
        else:
            items.append('<li><a href="%s%s/">%s</a></li>' % (base, loc["slug"], esc(loc["county"])))
    return '<nav class="locales" aria-label="Counties and cities"><ul>%s</ul></nav>' % "".join(items)


def tiles_html(listings, sample):
    counts = {}
    for l in listings:
        for c in l["categories"]:
            counts[c] = counts.get(c, 0) + 1
    out = []
    word = "listing"
    for c in CAT.values():
        n = counts.get(c["id"], 0)
        out.append('<li><button class="tile" type="button" data-cat="%s" aria-pressed="false" style="--c:%s"%s>%s<span><b>%s</b><small>%d %s%s</small></span></button></li>'
                   % (c["id"], c["color"], "" if n else " disabled", icon(c["id"], 26), esc(c["name"]), n, word, "" if n == 1 else "s"))
    return "".join(out)


def doc_li(l, base, sample):
    c = CAT[l["categories"][0]]
    cats = " ".join('%s<span>%s</span>' % (icon(i, 12), esc(CAT[i]["name"])) for i in l["categories"])
    if l["online_only"]:
        where = '<span class="pill online">Online</span><span>Serves the area; based in %s</span>' % esc(l["town"])
    else:
        where = '<span>%s</span>' % esc(place(l))
    photo = l.get("photo") or PLACEHOLDER_THUMB
    # A path (contains "/") is used as-is, so custom listing photos can live under images/listings/.
    # A bare name still means images/thumbs/<name>-320.jpg.
    thumb = photo if "/" in photo else "images/thumbs/%s-320.jpg" % photo
    tags = "".join("<li>%s</li>" % esc(t) for t in l["tags"] + l["subcategories"])
    return ('<li class="doc" style="--c:%s" id="%s"><a class="th" href="%slisting/%s.html" tabindex="-1" aria-hidden="true"><img src="%s%s" alt="" loading="lazy" decoding="async"></a>'
            '<div class="bd"><h3><a href="%slisting/%s.html">%s</a></h3><p class="meta">%s%s</p><p class="meta">%s</p><p class="desc">%s.</p><ul class="tags">%s</ul></div></li>'
            % (c["color"], esc(l["slug"]), base, esc(l["slug"]), base, thumb, base, esc(l["slug"]), esc(l["name"]),
               '<span class="pill">Sample</span>' if not is_real(l) else "", where, cats,
               esc(l["description"].split(". ")[0].rstrip(".")), tags))


def landing_page(listings, loc=None):
    """Landing page (loc=None) or a county page."""
    base = "../" if loc else ""
    sample = is_sample(listings)
    mixed = has_sample(listings)
    if loc:
        title, meta = loc["title"], loc["meta"]
        canon = "%s/%s/" % (DOMAIN, loc["slug"])
        n = len(listings)
        intro = ("Businesses, artists, parks, and public services in %s, including %s. "
                 "%d listing%s below; enter a ZIP code to sort by distance.") % (loc["full"], loc["towns"], n, "" if n == 1 else "s")
        head_block = ('<a href="../index.html" aria-label="NRV Directory home">%s</a>\n<h1 class="sr-only">%s</h1>'
                      % (LOGO_SVG, esc(loc["full"])))
        scope = '<script>window.NRV_BASE="../";window.NRV_SCOPE={county:%s,state:%s};</script>' % (json.dumps(loc["county"]), json.dumps(loc["state"]))
        default_radius = 0
        crumbs = '<nav class="crumbs top" aria-label="Breadcrumb"><a href="../index.html">Home</a> &rsaquo; <span>%s</span></nav>' % esc(loc["name"])
        n_pop = POPULATION_2025.get((loc["county"], loc["state"]))
        pop = ('<p class="pop-est">Estimated population: %s (U.S. Census Bureau, July 1, 2025)</p>' % format(n_pop, ",")) if n_pop else ""
        ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": loc["title"], "url": canon, "description": meta,
              "mainEntity": {"@type": "ItemList", "itemListElement": [
                  {"@type": "ListItem", "position": i + 1, "url": "%s/listing/%s.html" % (DOMAIN, l["slug"]), "name": l["name"]} for i, l in enumerate(listings)]}}
        bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "NRV Directory", "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": loc["name"], "item": canon}]}
    else:
        title, meta = HOME_TITLE, HOME_META
        canon = DOMAIN + "/"
        head_block = '%s\n<h1 class="sr-only">NRV Directory</h1>' % LOGO_SVG
        scope = '<script>window.NRV_BASE="";window.NRV_SCOPE=null;</script>'
        default_radius = 25
        crumbs = ""
        pop = ""
        ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "NRV Directory", "url": canon}
        bc = None
    radius_opts = "".join('<option value="%s"%s>%s</option>' % (v, " selected" if v == default_radius else "", t) for v, t in
                          [(5, "Within 5 mi"), (10, "Within 10 mi"), (25, "Within 25 mi"), (50, "Within 50 mi"), (0, "Any distance")])
    ld_tags = '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, indent=1)
    if bc:
        ld_tags += '<script type="application/ld+json">%s</script>\n' % json.dumps(bc, indent=1)
    status = "%d listing%s, sorted by name. Enter a ZIP code to sort by distance." % (len(listings), "" if len(listings) == 1 else "s")
    if mixed:
        bar = ('<div class="sample-bar">Prototype. Listings marked "Sample" are invented for design testing; the others are real businesses.</div>'
               if any(is_real(l) for l in listings) else
               '<div class="sample-bar">Design prototype with invented sample data. None of these listings are real. <a href="%spitches.html">See the three listing-page designs</a></div>' % base)
    else:
        bar = ""
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(meta)s">
%(robots)s<link rel="canonical" href="%(canon)s">
<meta property="og:type" content="website"><meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(meta)s"><meta property="og:url" content="%(canon)s">
<link rel="icon" href="%(base)sfavicon.ico" sizes="any">
<link rel="icon" href="%(base)sfavicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="%(base)sapple-touch-icon.png">
<link rel="stylesheet" href="%(base)scss/site.css"><link rel="stylesheet" href="%(base)scss/landing.css">
%(ld)s</head>
<body>
%(bar)s
<header class="masthead">
%(head)s
<div class="riverbar">%(wavy)s
<form class="hero-search" id="hero-search" role="search">
<label class="sr-only" for="radius">Within distance</label>
<select class="hero-sel" id="radius" aria-label="Within distance">%(radius)s</select>
<label class="sr-only" for="zip">ZIP code</label>
<input class="zip" id="zip" inputmode="numeric" maxlength="5" placeholder="ZIP code" autocomplete="postal-code">
<label class="sr-only" for="category">Category</label>
<select class="hero-sel hero-cat" id="category" aria-label="Category"></select>
<label class="sr-only" for="q">Keyword or Name</label>
<input class="hero-q" id="q" placeholder="Keyword / Name">
<button class="btn go" type="submit">Search</button>
<button class="btn locate" id="locate" type="button">Use my location</button>
</form></div>
%(locales)s
</header>
<main class="wrap">
%(crumbs)s%(pop)s<ul class="tiles" id="tiles">%(tiles)s</ul>

<h2 class="sec" id="search" style="margin-top:22px">Find what is closest</h2>
<section class="search" aria-label="Search options">
<div class="controls">
<button class="btn" id="random" type="button">Random Local Find!</button>
<button class="btn" id="reset" type="button">Reset</button>
<label class="check" style="margin-top:0"><input type="checkbox" id="online"> Include online listings regardless of distance</label>
</div>
</section>
<p class="status" id="status" aria-live="polite">%(status)s</p>
<ul class="doc-list" id="results">%(items)s</ul>
<p class="pitches">Note: ZIP distances use Census ZIP-area center points, so they are approximate. Listing positions come from the address where known, otherwise the town ZIP center.</p>
</main>
<footer class="footband">%(locales)s<p>New River Directory. Photos from Wikimedia Commons are credited in <a href="%(base)sphoto-credits.csv">photo-credits.csv</a>.</p><p class="data-link">%(footerlinks)s</p></footer>
%(scope)s<script src="%(base)sdata/sample-data.js"></script><script src="%(base)sdata/zips.js"></script>
<script src="%(base)sjs/search.js"></script><script src="%(base)sjs/app.js"></script>
</body></html>
''' % dict(title=esc(title), meta=esc(meta), robots=robots_meta(), canon=canon, base=base, ld=ld_tags, head=head_block, wavy=WAVY,
           locales=locales_nav(base, loc["slug"] if loc else None), crumbs=crumbs, tiles=tiles_html(listings, sample), bar=bar, radius=radius_opts,
           status=status, items="".join(doc_li(l, base, sample) for l in listings), scope=scope,
           footerlinks=footer_links(base), pop=pop)


# ---------------------------------------------------------------- listing pages (design B)
def jsonld(l, abs_img):
    d = {"@context": "https://schema.org", "@type": l["schema_type"], "name": l["name"], "description": l["description"],
         "url": "%s/listing/%s.html" % (DOMAIN, l["slug"])}
    if abs_img:
        d["image"] = abs_img
    if l["online_only"]:
        d["areaServed"] = {"@type": "AdministrativeArea", "name": "New River Valley"}
        d["address"] = {"@type": "PostalAddress", "addressLocality": l["town"], "addressRegion": l["state"], "addressCountry": "US"}
    else:
        d["address"] = {"@type": "PostalAddress", "addressLocality": l["town"], "addressRegion": l["state"],
                        "postalCode": l["zip"], "addressCountry": "US"}
        if l.get("address"):
            d["address"]["streetAddress"] = l["address"]
        d["geo"] = {"@type": "GeoCoordinates", "latitude": l["lat"], "longitude": l["lon"]}
        if l.get("phone"):
            d["telephone"] = l["phone"]
    if l.get("website"):
        d["sameAs"] = [l["website"]]
    return d


def loc_for(l):
    for loc in LOCALITIES:
        if loc["county"] == l["county"] and loc["state"] == l["state"]:
            return loc
    return None


def breadcrumb(l):
    c = CAT[l["categories"][0]]
    loc = loc_for(l)
    items = [("NRV Directory", DOMAIN + "/")]
    if loc:
        items.append((loc["name"], "%s/%s/" % (DOMAIN, loc["slug"])))
    items.append((c["name"], "%s/?category=%s" % (DOMAIN, c["id"])))
    elems = [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]
    elems.append({"@type": "ListItem", "position": len(items) + 1, "name": l["name"]})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": elems}


def facts_dl(l):
    rows = []
    if l["online_only"]:
        rows.append(("Where", esc("Online. Serves the New River Valley (based in %s, %s)" % (l["town"], county_label(l)))))
    elif l.get("address"):
        rows.append(("Address", esc("%s, %s, %s %s" % (l["address"], l["town"], l["state"], l["zip"]))))
    else:
        rows.append(("Location", esc("%s, %s" % (l["town"], county_label(l)))))
        rows.append(("County", esc(county_label(l))))
    if l.get("phone"):
        rows.append(("Phone", esc(l["phone"])))
    if l.get("website"):
        rows.append(("Website", '<a href="%s" rel="nofollow noopener">%s</a>' % (esc(l["website"]), esc(l["website"].replace("https://", "")))))
    if l.get("hours_note"):
        rows.append(("Hours", esc(l["hours_note"])))
    if l.get("date_verified"):
        rows.append(("Last verified", esc(l["date_verified"]) + ("" if is_real(l) else " (sample)")))
    if is_real(l) and l.get("source_url"):
        rows.append(("Source", '%s (<a href="%s" rel="nofollow noopener">source page</a>)' % (esc(l["source"]), esc(l["source_url"]))))
    elif l.get("source"):
        rows.append(("Source", esc(l["source"])))
    return '<dl class="facts">' + "".join("<dt>%s</dt><dd>%s</dd>" % (k, v) for k, v in rows) + "</dl>"



def former_businesses_html(l):
    """Optional 'Formerly at this location' section. Empty or missing renders nothing."""
    items = l.get("former_businesses") or []
    if not isinstance(items, list):
        items = [items]
    lis = []
    for item in items:
        if isinstance(item, dict):
            name = (item.get("name") or "").strip()
            years = (item.get("years") or "").strip()
            note = (item.get("note") or "").strip()
            if not (name or years or note):
                continue
            bits = []
            if name:
                bits.append("<b>%s</b>" % esc(name))
            if years:
                bits.append(esc(years))
            text = " ".join(bits)
            if note:
                text = (text + " &mdash; " if text else "") + esc(note)
            lis.append("<li>%s</li>" % text)
        else:
            text = str(item).strip()
            if text:
                lis.append("<li>%s</li>" % esc(text))
    if not lis:
        return ""
    return '<section class="former-businesses"><h2>Formerly at this location</h2><ul>%s</ul></section>' % "".join(lis)


def photo_history_html(l):
    """Optional historical photo strip. Empty or missing renders nothing."""
    items = l.get("photo_history") or []
    if not isinstance(items, list):
        return ""
    figs = []
    for item in items:
        if isinstance(item, dict):
            src = (item.get("src") or "").strip()
            date = (item.get("date") or "").strip()
            caption = (item.get("caption") or "").strip()
        else:
            src = str(item).strip()
            date = ""
            caption = ""
        if not src:
            continue
        label = " &mdash; ".join(esc(x) for x in (date, caption) if x)
        alt = caption or date or "Earlier photo"
        figs.append('<figure><a href="../%s"><img src="../%s" alt="%s" loading="lazy"></a>%s</figure>'
                    % (esc(src), esc(src), esc(alt), ("<figcaption>%s</figcaption>" % label) if label else ""))
    if not figs:
        return ""
    return '<section class="photo-history"><h2>Historical Photos</h2><div class="photo-history-strip">%s</div></section>' % "".join(figs)


def listing_map_html(l):
    """Shared 13-locality county map (drawn by js/nrv-map.js) with a pin for this listing, if located."""
    attrs = ' data-county="%s" data-state="%s"' % (esc(l.get("county", "")), esc(l.get("state", "VA")))
    lat, lon = l.get("lat"), l.get("lon")
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)) and not isinstance(lat, bool) and not isinstance(lon, bool):
        attrs += ' data-lat="%s" data-lng="%s"' % (repr(float(lat)), repr(float(lon)))
    cap = "Pin marks this listing's location." if "data-lat" in attrs else "Location not mapped for this listing."
    return ('<section class="nrv-map-block"><h2>On the map</h2>'
            '<div class="nrv-listing-map"%s data-base="../"></div>'
            '<p class="side-note nrv-map-caption">%s Select a county to open its directory.</p></section>' % (attrs, cap))


def update_map_live(listings):
    """Rewrite the live-county block in js/nrv-map.js with current slugs and listing counts."""
    path = os.path.join(ROOT, "js", "nrv-map.js")
    if not os.path.exists(path):
        return
    live = {}
    for loc in LOCALITIES:
        n = sum(1 for l in listings if l.get("county") == loc["county"] and l.get("state", "VA") == loc["state"]
                and l.get("status", "real") == "real")
        if n:
            live[loc["county"]] = {"slug": loc["slug"], "n": n}
    with open(path, encoding="utf-8") as f:
        js = f.read()
    start, end = "/* NRV_MAP_LIVE_START */", "/* NRV_MAP_LIVE_END */"
    i, j = js.find(start), js.find(end)
    if i < 0 or j < 0:
        return
    js = js[:i + len(start)] + "\n  var LIVE = " + json.dumps(live, separators=(",", ":")) + ";\n  " + js[j:]
    with open(path, "w", encoding="utf-8") as f:
        f.write(js)


def listing_page(l):

    cname = CAT[l["categories"][0]]["name"]
    sub = l["subcategories"][0] if l["subcategories"] else CAT[l["categories"][0]]["name"]
    loc = loc_for(l)
    where = "online, serving the New River Valley" if l["online_only"] else "%s, %s" % (l["town"], loc["full"] if loc else county_label(l))
    desc = "%s: %s listing in %s.%s" % (l["name"], sub.lower(), where, " Sample data for design testing." if not is_real(l) else "")
    abs_img = "" if not l.get("photos") else "%s/%s" % (DOMAIN, l["photos"][0])
    title = "%s | %s in %s | NRV Directory" % (l["name"], sub, ("%s, %s" % (l["town"], l["state"])) if not l["online_only"] else "the NRV")
    imgs = [("../" + x, "") for x in l.get("photos", [])] or [("../" + PLACEHOLDER, PLACEHOLDER_ALT)]
    many = len(imgs) > 1
    thumbs = cap = script = ""
    if many:
        thumbs = '<div class="g-thumbs">' + "".join(
            '<button type="button" class="g-thumb%s" data-src="%s" data-alt="%s"><img src="%s" alt="%s" loading="lazy"></button>'
            % (" on" if i == 0 else "", a, esc(alt), a, esc(alt)) for i, (a, alt) in enumerate(imgs)) + "</div>"
        script = ("<script>(function(){var m=document.getElementById('gmain'),c=document.getElementById('gcap');var bs=document.querySelectorAll('.g-thumb');"
                  "for(var i=0;i<bs.length;i++){bs[i].addEventListener('click',function(){for(var j=0;j<bs.length;j++)bs[j].classList.remove('on');this.classList.add('on');"
                  "m.src=this.getAttribute('data-src');m.alt=this.getAttribute('data-alt');if(c)c.textContent=this.getAttribute('data-alt');});}})();</script>")
        if imgs[0][1]:
            cap = '<figcaption id="gcap">%s</figcaption>' % esc(imgs[0][1])
    cls = "g-main placeholder" if imgs[0][1] == PLACEHOLDER_ALT else "g-main"
    badges = "".join('<a class="badge" href="../index.html?category=%s">%s %s</a>' % (cid, icon(cid, 14), esc(CAT[cid]["name"])) for cid in l["categories"])
    tags = '<ul class="tags">' + "".join("<li>%s</li>" % esc(t) for t in l["tags"] + l["subcategories"]) + "</ul>"
    crumb = '<a href="../index.html">Home</a> &rsaquo; '
    if loc:
        crumb += '<a href="../%s/">%s</a> &rsaquo; ' % (loc["slug"], esc(loc["name"]))
    crumb += '<a href="../index.html?category=%s">%s</a> &rsaquo; <span>%s</span>' % (l["categories"][0], esc(cname), esc(l["name"]))
    mini = ('<a class="mini-logo" href="../index.html" aria-label="NRV Directory home"><svg viewBox="0 0 128 128" width="34" height="34" aria-hidden="true"> <g transform="translate(2.000 2.000) scale(1.03333)"> <defs><clipPath id="mini"><circle cx="60" cy="60" r="53.5"/></clipPath><linearGradient id="minisky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6eff4"/><stop offset="1" stop-color="#f7faf8"/></linearGradient><linearGradient id="miniriv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b8fb0"/><stop offset="1" stop-color="#2f627f"/></linearGradient></defs> <circle cx="60" cy="60" r="58" fill="#f7faf8" stroke="#3d5a3a" stroke-width="4"/> <circle cx="60" cy="60" r="54.6" fill="none" stroke="#2f627f" stroke-width="1.1"/> <g clip-path="url(#mini)"> <rect x="0" y="0" width="120" height="120" fill="url(#minisky)"/> <path d="M2 66 C12 60 18 50 27 52 C34 53 38 44 45 46 C52 48 56 58 64 55 C72 52 78 40 86 43 C94 46 100 56 118 52 L118 120 L2 120 Z" fill="#8fae93"/> <path d="M2 76 C10 70 16 60 24 62 C31 64 36 55 43 58 C49 60.5 52 67 57 70 C60 71.8 63 71.8 66 70 C71 67 76 53 85 55 C93 58 101 68 118 64 L118 120 L2 120 Z" fill="#5f7f5a"/> <path d="M2 88 C9 82 14 72 22 74 C29 76 34 68 40 71 C45 73.5 50 70 57.5 70.5 C57.5 75.5 61.0 79.0 59.5 83.5 C58.0 88.0 48.0 89.0 44.0 94.0 C40.0 99.0 42.5 104.5 45.5 110.0 C47.0 113.0 46.5 117.0 45.0 122.0 L2 122 Z" fill="#3d5a3a"/> <path d="M65.5 70.5 C72 68 77 66 86 69 C94 70 99 78 106 76 C111 74.5 114 76 118 75 L118 122 L62.5 122 C64.0 118.0 65.5 114.5 64.5 111.0 C63.0 105.5 52.0 104.0 53.5 97.5 C55.0 91.0 67.0 90.0 68.5 84.5 C70.0 79.0 66.0 76.0 65.5 70.5 Z" fill="#3d5a3a"/> <path d="M57.5 70.5 C57.5 75.5 61.0 79.0 59.5 83.5 C58.0 88.0 48.0 89.0 44.0 94.0 C40.0 99.0 42.5 104.5 45.5 110.0 C47.0 113.0 46.5 117.0 45.0 122.0 L62.5 122 C64.0 118.0 65.5 114.5 64.5 111.0 C63.0 105.5 52.0 104.0 53.5 97.5 C55.0 91.0 67.0 90.0 68.5 84.5 C70.0 79.0 66.0 76.0 65.5 70.5 Z" fill="url(#miniriv)"/> <path d="M62 75 C64 78.5 65.5 80.5 64.5 84 C63.5 87.5 55 89.5 52 93.5" fill="none" stroke="#cfe3ef" stroke-width="1.3" stroke-linecap="round" opacity=".9"/> <path d="M49 100 C48.5 104 54 106 56.5 109.5" fill="none" stroke="#cfe3ef" stroke-width="1.6" stroke-linecap="round" opacity=".85"/> </g></g> </svg><span>NRV Directory</span></a>')
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
%(robots)s<link rel="canonical" href="%(domain)s/listing/%(slug)s.html">
<meta property="og:type" content="website"><meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">%(ogimg)s
<link rel="icon" href="../favicon.ico" sizes="any">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<link rel="stylesheet" href="../css/site.css"><link rel="stylesheet" href="../css/listing.css"><link rel="stylesheet" href="../css/listing-draft4.css">
<script type="application/ld+json">%(ld)s</script>
<script type="application/ld+json">%(bc)s</script>
</head>
<body class="listing vB">%(samplebar)s<header class="topbar">%(mini)s<nav class="crumbs" aria-label="Breadcrumb">%(crumb)s</nav></header>
<main class="wrap b-grid"><article class="paper">
<p class="eyebrow">%(sub)s</p><h1>%(name)s</h1><div class="badges">%(badges)s</div>
<figure class="%(cls)s"><img id="gmain" src="%(m0)s" alt="%(a0)s">%(cap)s</figure>
%(thumbs)s
<h2>About</h2><p class="lede">%(d)s</p><h2>Also listed as</h2>%(tags)s
%(former)s%(history)s
%(map)s</article>
<aside class="side paper"><h2>Details</h2>%(facts)s<p class="side-note">Have a photo of this business? It can be added later.</p></aside></main>
%(script)s%(mapscript)s<footer class="foot">%(foot)s</footer></body></html>
''' % dict(title=esc(title), desc=esc(desc), robots=robots_meta(), domain=DOMAIN, slug=esc(l["slug"]),
           ogimg=('<meta property="og:image" content="%s">' % abs_img) if abs_img else "",
           ld=json.dumps(jsonld(l, abs_img), indent=2), bc=json.dumps(breadcrumb(l), indent=2),
           samplebar='<div class="sample-bar">Sample listing for design testing. Not a real business.</div>' if not is_real(l) else "",
           mini=mini, crumb=crumb, sub=esc(sub), name=esc(l["name"]), badges=badges, cls=cls, m0=imgs[0][0], a0=esc(imgs[0][1]), cap=cap,
           thumbs=thumbs, d=esc(l["description"]), tags=tags, facts=facts_dl(l), script=script,
           former=former_businesses_html(l), history=photo_history_html(l),
           map=listing_map_html(l), mapscript='<script src="../js/nrv-map.js" defer></script>',
           foot=('Prototype with invented sample data. The listing image is the "NRV Business" placeholder until a real photo is added.' if not is_real(l)
                 else 'The listing image is the "NRV Business" placeholder until a photo is added.') + ' ' + footer_links("../"))


# U.S. Census Bureau Population Estimates Program, Vintage 2025: resident population estimate for July 1, 2025,
# from co-est2025-alldata.csv (POPESTIMATE2025). Keyed by (county, state) as used in LOCALITIES.
POP_VINTAGE = "U.S. Census Bureau, July 1, 2025 estimate (Vintage 2025)"
POPULATION_2025 = {
    ("Montgomery", "VA"): 98434,
    ("Pulaski", "VA"): 33586,
    ("Giles", "VA"): 16564,
    ("Floyd", "VA"): 15789,
    ("Radford", "VA"): 17243,
    ("Tazewell", "VA"): 38635,
    ("Bland", "VA"): 6151,
    ("Mercer", "WV"): 57503,
    ("Monroe", "WV"): 12491,
    ("Summers", "WV"): 11532,
}


# ---------------------------------------------------------------- public data page
DATA_PAGE = "about-the-data"
DATA_CSV = "public-counts.csv"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def long_date(d):
    """'2026-12-14' -> 'December 14, 2026'; anything else is returned unchanged."""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", d or "")
    return "%s %d, %s" % (MONTHS[int(m.group(2)) - 1], int(m.group(3)), m.group(1)) if m else (d or "")


def write_data_page(data):
    """Writes about-the-data/index.html and about-the-data/public-counts.csv: counts of real public listings only.
    Unverified entries, notes, web_presence and sample listings are never counted or named here."""
    import csv
    import io
    cats = data["categories"]
    real = [l for l in data["listings"] if l.get("status") == "real"]
    locs = [loc for loc in LOCALITIES if any(l.get("county") == loc["county"] and l.get("state", "VA") == loc["state"] for l in real)]
    soon = [loc for loc in LOCALITIES if loc not in locs]

    def in_loc(l, loc):
        return l.get("county") == loc["county"] and l.get("state", "VA") == loc["state"]

    dates = [l.get("date_verified") for l in real if l.get("date_verified")]
    latest = max(dates) if dates else ""
    short = [loc["name"] for loc in locs]

    def table(head, rows, foot=None):
        h = '<div class="tscroll" tabindex="0"><table class="dtable"><thead><tr><th scope="col">%s</th>%s<th scope="col">Total</th></tr></thead><tbody>' % (
            esc(head), "".join('<th scope="col">%s</th>' % esc(x) for x in short))
        for label, cells, total, dot in rows:
            h += '<tr><th scope="row">%s%s</th>%s<td>%d</td></tr>' % (dot, esc(label), "".join("<td>%d</td>" % n for n in cells), total)
        h += "</tbody>"
        if foot:
            h += '<tfoot><tr><th scope="row">%s</th>%s<td>%d</td></tr>' % (esc(foot[0]), "".join("<td>%d</td>" % n for n in foot[1]), foot[2])
            if len(foot) > 3:   # optional extra footer rows of already formatted cells: (label, [cells], total)
                for label, cells, total in foot[3]:
                    h += '<tr class="poprow"><th scope="row">%s</th>%s<td>%s</td></tr>' % (esc(label), "".join("<td>%s</td>" % esc(x) for x in cells), esc(total))
            h += "</tfoot>"
        return h + "</table></div>"

    # top category x locality
    grid_rows, csv_rows = [], []
    for c in cats:
        cells = [sum(1 for l in real if in_loc(l, loc) and c["id"] in l.get("categories", [])) for loc in locs]
        grid_rows.append((c["name"], cells, sum(cells), icon(c["id"], 16) + " "))
        for loc, n in zip(locs, cells):
            csv_rows.append(["top category", c["name"], "", loc["full"], n])
    # totals count each listing once, even when it is listed under more than one top category
    col_tot = [sum(1 for l in real if in_loc(l, loc)) for loc in locs]
    pops = [POPULATION_2025.get((loc["county"], loc["state"])) for loc in locs]
    pop_row = ("Population (2025 est.)", [format(n, ",") if n else "" for n in pops], format(sum(n for n in pops if n), ","))
    grid = table("Top category", grid_rows, ("All listings (each counted once)", col_tot, sum(col_tot), [pop_row]))

    # per-category subcategory tables
    subs_html, subs_nav = [], []
    for c in cats:
        subs = list(c.get("subcategories", []))
        own = set(subs)
        if any(c["id"] in l.get("categories", []) and not any(x in own for x in (l.get("subcategories") or [])) for l in real):
            subs.append(None)   # listings in the category with none of its subcategories
        rows = []
        for sub in subs:
            def match(l, sub=sub):
                if c["id"] not in l.get("categories", []):
                    return False
                ls = l.get("subcategories") or []
                return (not any(x in own for x in ls)) if sub is None else (sub in ls)
            cells = [sum(1 for l in real if in_loc(l, loc) and match(l)) for loc in locs]
            label = sub if sub is not None else "(no subcategory)"
            rows.append((label, cells, sum(cells), ""))
            for loc, n in zip(locs, cells):
                csv_rows.append(["subcategory", c["name"], label, loc["full"], n])
        if not rows:
            continue
        subs_nav.append('<li><a href="#%s">%s</a></li>' % (c["id"], esc(c["name"])))
        subs_html.append('<h3 id="%s">%s%s</h3>%s' % (c["id"], icon(c["id"], 18), esc(c["name"]), table("Subcategory", rows)))

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["level", "top_category", "subcategory", "locality", "real_listings"])
    w.writerows(csv_rows)
    write("%s/%s" % (DATA_PAGE, DATA_CSV), buf.getvalue())

    soon_txt = ""
    if soon:
        names = [loc["full"] for loc in soon]
        soon_txt = "<p>%s: coming soon.</p>" % esc(", ".join(names[:-1]) + ("; and " if len(names) > 2 else " and " if len(names) > 1 else "") + names[-1])
    n_real = len(real)
    intro = ('<p>The tables on this page count the %d verified public listings in the directory, by category and by locality. '
             'A listing is counted once it has been checked against the business\'s own website or at least two independent public sources. '
             'The most recent verification date is %s.</p>'
             '<p>A listing that belongs to more than one top category is counted in each of them, so the category rows can add up to more than the total. The counts are not exhaustive. Businesses and places that have not yet been checked are not counted, so a low number can mean '
             'that checking is still in progress. The directory aims to keep these the most complete and accurate public listings available, '
             'and the tables are updated each time the site is rebuilt.</p>%s') % (n_real, esc(long_date(latest)), soon_txt)
    title = "About the Data: Listing Counts by Category and Locality | NRV Directory"
    meta = "Counts of verified public listings in the NRV Directory by category, subcategory, and locality, with the latest verification date and a CSV download."
    mini = ('<a class="mini-logo" href="../index.html" aria-label="NRV Directory home"><svg viewBox="0 0 128 128" width="34" height="34" aria-hidden="true"> <g transform="translate(2.000 2.000) scale(1.03333)"> <defs><clipPath id="mini"><circle cx="60" cy="60" r="53.5"/></clipPath><linearGradient id="minisky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6eff4"/><stop offset="1" stop-color="#f7faf8"/></linearGradient><linearGradient id="miniriv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b8fb0"/><stop offset="1" stop-color="#2f627f"/></linearGradient></defs> <circle cx="60" cy="60" r="58" fill="#f7faf8" stroke="#3d5a3a" stroke-width="4"/> <circle cx="60" cy="60" r="54.6" fill="none" stroke="#2f627f" stroke-width="1.1"/> <g clip-path="url(#mini)"> <rect x="0" y="0" width="120" height="120" fill="url(#minisky)"/> <path d="M2 66 C12 60 18 50 27 52 C34 53 38 44 45 46 C52 48 56 58 64 55 C72 52 78 40 86 43 C94 46 100 56 118 52 L118 120 L2 120 Z" fill="#8fae93"/> <path d="M2 76 C10 70 16 60 24 62 C31 64 36 55 43 58 C49 60.5 52 67 57 70 C60 71.8 63 71.8 66 70 C71 67 76 53 85 55 C93 58 101 68 118 64 L118 120 L2 120 Z" fill="#5f7f5a"/> <path d="M2 88 C9 82 14 72 22 74 C29 76 34 68 40 71 C45 73.5 50 70 57.5 70.5 C57.5 75.5 61.0 79.0 59.5 83.5 C58.0 88.0 48.0 89.0 44.0 94.0 C40.0 99.0 42.5 104.5 45.5 110.0 C47.0 113.0 46.5 117.0 45.0 122.0 L2 122 Z" fill="#3d5a3a"/> <path d="M65.5 70.5 C72 68 77 66 86 69 C94 70 99 78 106 76 C111 74.5 114 76 118 75 L118 122 L62.5 122 C64.0 118.0 65.5 114.5 64.5 111.0 C63.0 105.5 52.0 104.0 53.5 97.5 C55.0 91.0 67.0 90.0 68.5 84.5 C70.0 79.0 66.0 76.0 65.5 70.5 Z" fill="#3d5a3a"/> <path d="M57.5 70.5 C57.5 75.5 61.0 79.0 59.5 83.5 C58.0 88.0 48.0 89.0 44.0 94.0 C40.0 99.0 42.5 104.5 45.5 110.0 C47.0 113.0 46.5 117.0 45.0 122.0 L62.5 122 C64.0 118.0 65.5 114.5 64.5 111.0 C63.0 105.5 52.0 104.0 53.5 97.5 C55.0 91.0 67.0 90.0 68.5 84.5 C70.0 79.0 66.0 76.0 65.5 70.5 Z" fill="url(#miniriv)"/> <path d="M62 75 C64 78.5 65.5 80.5 64.5 84 C63.5 87.5 55 89.5 52 93.5" fill="none" stroke="#cfe3ef" stroke-width="1.3" stroke-linecap="round" opacity=".9"/> <path d="M49 100 C48.5 104 54 106 56.5 109.5" fill="none" stroke="#cfe3ef" stroke-width="1.6" stroke-linecap="round" opacity=".85"/> </g></g> </svg><span>NRV Directory</span></a>')
    page = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(meta)s">
%(robots)s<link rel="canonical" href="%(domain)s/%(page)s/">
<link rel="icon" href="../favicon.ico" sizes="any">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<link rel="stylesheet" href="../css/site.css"><link rel="stylesheet" href="../css/listing.css"><link rel="stylesheet" href="../css/landing.css"><link rel="stylesheet" href="../css/data.css">
</head>
<body class="datapage"><header class="topbar">%(mini)s<nav class="crumbs" aria-label="Breadcrumb"><a href="../index.html">Home</a> &rsaquo; <span>About the data</span></nav></header>
<main class="wrap data">
<h1>About the data</h1>
<div class="intro">%(intro)s</div>
<p class="dl"><a class="btn" href="%(csv)s" download>Download the counts (CSV)</a></p>
<h2 class="sec">Listings by top category and locality</h2>
<p class="note">Verified public listings. Columns are localities; the last column is the total.</p>
%(grid)s
<p class="note pop-src">Population estimates: %(popsrc)s.</p>
<h2 class="sec">Listings by subcategory and locality</h2>
<ul class="jump">%(nav)s</ul>
%(subs)s
</main>
<footer class="footband">%(locales)s<p>New River Directory. Photos from Wikimedia Commons are credited in <a href="../photo-credits.csv">photo-credits.csv</a>.</p><p class="data-link">%(footerlinks)s</p></footer>
</body></html>
''' % dict(title=esc(title), meta=esc(meta), robots=robots_meta(), domain=DOMAIN, page=DATA_PAGE, mini=mini, intro=intro, csv=DATA_CSV,
           grid=grid, popsrc=esc(POP_VINTAGE), nav="".join(subs_nav), subs="\n".join(subs_html), locales=locales_nav("../"),
           footerlinks=footer_links("../", "about"))
    write("%s/index.html" % DATA_PAGE, page)


# ---------------------------------------------------------------- footer links and closed businesses page
CLOSED_PAGE = "closed"
CLOSED_DATA = os.path.join("data", "closed-businesses.json")
CLOSED_FIELDS = ("name", "former_names", "town", "county", "state", "address", "category", "summary",
                 "current_listing_slug", "current_listing_name")


def footer_links(base, current=None):
    """'About the data' and 'Permanently Closed Businesses' links for the footer. base is "" at the root, "../" one level down."""
    about = '<a href="%s%s/"%s>About the data</a>' % (base, DATA_PAGE, ' aria-current="page"' if current == "about" else "")
    closed = '<a href="%s%s/"%s>Permanently Closed Businesses</a>' % (base, CLOSED_PAGE, ' aria-current="page"' if current == "closed" else "")
    return about + " &middot; " + closed


def county_full(county, state):
    for loc in LOCALITIES:
        if loc["county"] == county and loc["state"] == state:
            return loc["full"]
    return county_label({"county": county, "state": state})


def write_closed_page(data):
    """Writes closed/index.html from data/closed-businesses.json: businesses confirmed permanently closed,
    kept as a historical reference and never mixed into the active listings or search."""
    path = os.path.join(ROOT, CLOSED_DATA)
    entries = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            entries = json.load(f).get("businesses", [])
    active = dict((l["slug"], l) for l in data["listings"])
    clean = []
    for e in entries:
        extra = [k for k in e if k not in CLOSED_FIELDS]
        if extra:
            raise SystemExit("%s: %s has fields that are not public: %s" % (CLOSED_DATA, e.get("name"), ", ".join(sorted(extra))))
        slug = e.get("current_listing_slug")
        if slug and slug not in active:
            raise SystemExit("%s: %s links to %s, which is not an active listing" % (CLOSED_DATA, e.get("name"), slug))
        clean.append(e)

    def sort_key(e):
        return (county_full(e.get("county", ""), e.get("state", "VA")).lower(), (e.get("town") or "").lower(), e["name"].lower())

    groups = []   # [(county label, [(town, [entries])])]
    for e in sorted(clean, key=sort_key):
        clabel = county_full(e.get("county", ""), e.get("state", "VA"))
        if not groups or groups[-1][0] != clabel:
            groups.append((clabel, []))
        towns = groups[-1][1]
        town = e.get("town") or ""
        if not towns or towns[-1][0] != town:
            towns.append((town, []))
        towns[-1][1].append(e)

    sections = []
    for clabel, towns in groups:
        parts = ['<section class="closed-county"><h2 class="sec">%s</h2>' % esc(clabel)]
        for town, items in towns:
            if town:
                parts.append("<h3>%s</h3>" % esc(town))
            lis = []
            for e in items:
                bits = ['<span class="closed-name">%s</span>' % esc(e["name"])]
                former = [x for x in (e.get("former_names") or []) if x]
                if former:
                    bits.append('<span class="closed-former">formerly %s</span>' % esc(", ".join(former)))
                where = ", ".join(x for x in [e.get("address") or "", e.get("town") or ""] if x)
                if where:
                    bits.append('<span class="closed-where">%s</span>' % esc(where))
                if e.get("category"):
                    bits.append('<span class="closed-cat">%s</span>' % esc(e["category"]))
                if e.get("summary"):
                    bits.append('<span class="closed-summary">%s</span>' % esc(e["summary"]))
                slug = e.get("current_listing_slug")
                if slug:
                    bits.append('<span class="closed-now">Now occupied by <a href="../listing/%s.html">%s</a></span>'
                                % (esc(slug), esc(e.get("current_listing_name") or active[slug]["name"])))
                lis.append('<li>%s</li>' % '<span class="closed-sep"> &middot; </span>'.join(bits))
            parts.append('<ul class="closed-list">%s</ul>' % "".join(lis))
        parts.append("</section>")
        sections.append("\n".join(parts))

    n = len(clean)
    title = "Permanently Closed Businesses \u2014 New River Directory"
    meta = ("Businesses in the New River Valley and nearby counties that are permanently closed, kept as a historical "
            "reference separate from the active listings in the New River Directory.")
    intro = ("<p>These %d businesses are permanently closed. They are kept here as a historical reference, "
             "separate from the active listings, so they do not appear in the directory's search results.</p>"
             "<p>Where another business now occupies the same location, that is noted with the entry.</p>") % n
    mini = ('<a class="mini-logo" href="../index.html" aria-label="NRV Directory home"><svg viewBox="0 0 128 128" width="34" height="34" aria-hidden="true"> <g transform="translate(2.000 2.000) scale(1.03333)"> <defs><clipPath id="mini"><circle cx="60" cy="60" r="53.5"/></clipPath><linearGradient id="minisky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6eff4"/><stop offset="1" stop-color="#f7faf8"/></linearGradient><linearGradient id="miniriv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b8fb0"/><stop offset="1" stop-color="#2f627f"/></linearGradient></defs> <circle cx="60" cy="60" r="58" fill="#f7faf8" stroke="#3d5a3a" stroke-width="4"/> <circle cx="60" cy="60" r="54.6" fill="none" stroke="#2f627f" stroke-width="1.1"/> <g clip-path="url(#mini)"> <rect x="0" y="0" width="120" height="120" fill="url(#minisky)"/> <path d="M2 66 C12 60 18 50 27 52 C34 53 38 44 45 46 C52 48 56 58 64 55 C72 52 78 40 86 43 C94 46 100 56 118 52 L118 120 L2 120 Z" fill="#8fae93"/> <path d="M2 76 C10 70 16 60 24 62 C31 64 36 55 43 58 C49 60.5 52 67 57 70 C60 71.8 63 71.8 66 70 C71 67 76 53 85 55 C93 58 101 68 118 64 L118 120 L2 120 Z" fill="#5f7f5a"/> <path d="M2 88 C9 82 14 72 22 74 C29 76 34 68 40 71 C45 73.5 50 70 57.5 70.5 C57.5 75.5 61.0 79.0 59.5 83.5 C58.0 88.0 48.0 89.0 44.0 94.0 C40.0 99.0 42.5 104.5 45.5 110.0 C47.0 113.0 46.5 117.0 45.0 122.0 L2 122 Z" fill="#3d5a3a"/> <path d="M65.5 70.5 C72 68 77 66 86 69 C94 70 99 78 106 76 C111 74.5 114 76 118 75 L118 122 L62.5 122 C64.0 118.0 65.5 114.5 64.5 111.0 C63.0 105.5 52.0 104.0 53.5 97.5 C55.0 91.0 67.0 90.0 68.5 84.5 C70.0 79.0 66.0 76.0 65.5 70.5 Z" fill="#3d5a3a"/> <path d="M57.5 70.5 C57.5 75.5 61.0 79.0 59.5 83.5 C58.0 88.0 48.0 89.0 44.0 94.0 C40.0 99.0 42.5 104.5 45.5 110.0 C47.0 113.0 46.5 117.0 45.0 122.0 L62.5 122 C64.0 118.0 65.5 114.5 64.5 111.0 C63.0 105.5 52.0 104.0 53.5 97.5 C55.0 91.0 67.0 90.0 68.5 84.5 C70.0 79.0 66.0 76.0 65.5 70.5 Z" fill="url(#miniriv)"/> <path d="M62 75 C64 78.5 65.5 80.5 64.5 84 C63.5 87.5 55 89.5 52 93.5" fill="none" stroke="#cfe3ef" stroke-width="1.3" stroke-linecap="round" opacity=".9"/> <path d="M49 100 C48.5 104 54 106 56.5 109.5" fill="none" stroke="#cfe3ef" stroke-width="1.6" stroke-linecap="round" opacity=".85"/> </g></g> </svg><span>NRV Directory</span></a>')
    page = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(meta)s">
%(robots)s<link rel="canonical" href="%(domain)s/%(page)s/">
<link rel="icon" href="../favicon.ico" sizes="any">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<link rel="stylesheet" href="../css/site.css"><link rel="stylesheet" href="../css/listing.css"><link rel="stylesheet" href="../css/landing.css"><link rel="stylesheet" href="../css/data.css">
</head>
<body class="datapage"><header class="topbar">%(mini)s<nav class="crumbs" aria-label="Breadcrumb"><a href="../index.html">Home</a> &rsaquo; <span>Permanently Closed Businesses</span></nav></header>
<main class="wrap data closed">
<h1>Permanently Closed Businesses</h1>
<div class="intro">%(intro)s</div>
%(sections)s
</main>
<footer class="footband">%(locales)s<p>New River Directory. Photos from Wikimedia Commons are credited in <a href="../photo-credits.csv">photo-credits.csv</a>.</p><p class="data-link">%(footerlinks)s</p></footer>
</body></html>
''' % dict(title=esc(title), meta=esc(meta), robots=robots_meta(), domain=DOMAIN, page=CLOSED_PAGE, mini=mini,
           intro=intro, sections="\n".join(sections), locales=locales_nav("../"), footerlinks=footer_links("../", "closed"))
    write("%s/index.html" % CLOSED_PAGE, page)
    return n


# ---------------------------------------------------------------- main
def write_coverage(data):
    """Writes reports/coverage.csv and reports/coverage.md from the public data only: counts of real listings by
    subcategory and locality, and holes. Hidden listings, internal notes and web_presence live in the private store
    outside the repo; the private reports are written by that store's private_reports.py."""
    import csv
    import io
    cats = data["categories"]
    locs = [(loc["county"], loc["state"], loc["full"]) for loc in LOCALITIES]
    NO_SUB = "(no subcategory)"
    real = [l for l in data["listings"] if l.get("status") == "real"]

    def in_loc(l, county, state):
        return l.get("county") == county and l.get("state", "VA") == state

    def has_sub(l, cid, sub):
        if cid not in l.get("categories", []):
            return False
        subs = l.get("subcategories") or []
        if sub == NO_SUB:
            own = set()
            for c in cats:
                if c["id"] == cid:
                    own.update(c.get("subcategories", []))
            return not any(x in own for x in subs)
        return sub in subs

    rows = []
    sub_rows = {}      # (cid, sub) -> list of (label, real)
    for c in cats:
        subs = list(c.get("subcategories", []))
        if any(has_sub(l, c["id"], NO_SUB) for l in real):
            subs.append(NO_SUB)
        for sub in subs:
            sub_rows[(c["id"], sub)] = []
            for county, state, label in locs:
                mine = [l for l in real if in_loc(l, county, state) and has_sub(l, c["id"], sub)]
                dates = [l.get("date_verified") for l in mine if l.get("date_verified")]
                rows.append([c["name"], sub, label, len(mine), max(dates) if dates else ""])
                sub_rows[(c["id"], sub)].append((label, len(mine)))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["top_category", "subcategory", "locality", "real", "latest_date_verified"])
    w.writerows(rows)
    write("reports/coverage.csv", buf.getvalue())

    grid = {}
    for c in cats:
        for county, state, label in locs:
            grid[(c["id"], label)] = sum(1 for l in real if in_loc(l, county, state) and c["id"] in l.get("categories", []))
    short = [county if county != "Radford" else "Radford city" for county, state, label in locs]
    out = ["# Coverage report", "",
           "Regenerated by `python3 tools/build_pages.py` from `data/sample-data.json`. Do not edit by hand.",
           "Counts are real, verified public listings.", "",
           "Total: %d real listings." % len(real), ""]
    out += ["## 1. Top category by locality", "",
            "| Top category | " + " | ".join(short) + " | Total |",
            "|---|" + "---:|" * (len(short) + 1)]
    for c in cats:
        cells = [str(grid[(c["id"], label)]) for county, state, label in locs]
        out.append("| %s | %s | %d |" % (c["name"], " | ".join(cells), sum(grid[(c["id"], label)] for county, state, label in locs)))
    cells = [sum(1 for l in real if in_loc(l, county, state)) for county, state, label in locs]
    out += ["| **All listings** | " + " | ".join("**%d**" % x for x in cells) + " | **%d** |" % len(real), ""]

    out += ["## 2. Holes", "", "### Top categories with 0 real listings in a locality", ""]
    for c in cats:
        miss = [label for county, state, label in locs if grid[(c["id"], label)] == 0]
        if miss:
            out.append("- %s: %s" % (c["name"], ", ".join(miss)))
    out += ["", "### Subcategories with 0 real listings in a locality", ""]
    for c in cats:
        for sub in [k[1] for k in sub_rows if k[0] == c["id"]]:
            miss = [x[0] for x in sub_rows[(c["id"], sub)] if x[1] == 0]
            if miss:
                where = "all %d localities" % len(locs) if len(miss) == len(locs) else ", ".join(miss)
                out.append("- %s > %s: %s" % (c["name"], sub, where))
    out.append("")
    write("reports/coverage.md", "\n".join(out))


def main():
    with open(os.path.join(ROOT, "data", "sample-data.json"), encoding="utf-8") as f:
        data = json.load(f)
    CAT.clear()
    for c in data["categories"]:
        CAT[c["id"]] = c
    # The public data holds only real listings with public fields. Hidden (status "unverified") listings and the internal
    # fields note, web_presence and web_presence_note live in the private store outside the repo. If any of them turns up
    # here (for example from an old data file), stop rather than publish it.
    bad_status = [l.get("slug") for l in data["listings"] if l.get("status") != "real"]
    bad_fields = [l.get("slug") for l in data["listings"] if any(k in l for k in PRIVATE_FIELDS)]
    if bad_status or bad_fields:
        sys.exit("data/sample-data.json must hold only real listings and public fields. Not real: %s. With private fields (%s): %s"
                 % (", ".join(map(str, bad_status[:10])) or "none", ", ".join(PRIVATE_FIELDS), ", ".join(map(str, bad_fields[:10])) or "none"))
    listings = sorted([dict(l) for l in data["listings"]], key=lambda l: l["name"].lower())
    zips = {}
    zp = os.path.join(ROOT, "data", "zips.json")
    if os.path.exists(zp):
        with open(zp, encoding="utf-8") as f:
            zips = json.load(f)
        # keep the browser copy of the ZIP table in step with data/zips.json
        write("data/zips.js", "window.NRV_ZIPS = " + json.dumps(zips) + ";\n")
    for l in listings:
        l.setdefault("state", "VA")
        # defaults so an entry promoted from "unverified" builds even if some fields are still missing
        for k, v in (("subcategories", []), ("tags", []), ("photos", []), ("description", ""), ("photo", PLACEHOLDER_THUMB),
                     ("schema_type", "LocalBusiness"), ("online_only", False), ("address", ""), ("phone", ""), ("website", ""),
                     ("hours_note", ""), ("source", ""), ("source_url", ""), ("date_verified", "")):
            l.setdefault(k, v if not isinstance(v, list) else list(v))
        if ("lat" not in l or "lon" not in l) and l.get("zip") in zips:   # fall back to the ZIP center point
            l["lat"], l["lon"] = zips[l["zip"]]["lat"], zips[l["zip"]]["lon"]
        if "lat" not in l or "lon" not in l:   # no usable ZIP: use the center of a ZIP named for the town
            for zc in sorted(zips):
                if zips[zc].get("town") and zips[zc]["town"] == l.get("town") and zips[zc].get("state", l.get("state", "VA")) == l.get("state", "VA"):
                    l["lat"], l["lon"] = zips[zc]["lat"], zips[zc]["lon"]
                    l.setdefault("zip", zc)
                    break

    write("index.html", landing_page(listings))
    urls = [DOMAIN + "/"]
    for loc in LOCALITIES:
        mine = [l for l in listings if l["county"] == loc["county"] and l["state"] == loc["state"]]
        write("%s/index.html" % loc["slug"], landing_page(mine, loc))
        urls.append("%s/%s/" % (DOMAIN, loc["slug"]))
        print("%-12s %2d listings" % (loc["slug"], len(mine)))
    for l in listings:
        write("listing/%s.html" % l["slug"], listing_page(l))
        urls.append("%s/listing/%s.html" % (DOMAIN, l["slug"]))
    update_map_live(listings)
    write_data_page(data)
    urls.append("%s/%s/" % (DOMAIN, DATA_PAGE))
    n_closed = write_closed_page(data)
    urls.append("%s/%s/" % (DOMAIN, CLOSED_PAGE))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join("  <url><loc>%s</loc></url>\n" % u for u in urls) + "</urlset>\n")
    write("robots.txt", "# NRV Directory. Search engines may crawl the site.\n"
          "User-agent: *\nAllow: /\nDisallow: /reports/\nSitemap: %s/sitemap.xml\n" % DOMAIN)
    write_coverage(data)
    # the browser copy of the data (only real listings and public fields, like data/sample-data.json)
    public = dict(data)
    public["listings"] = [dict((k, v) for k, v in l.items() if k not in PRIVATE_FIELDS) for l in listings]
    write("data/sample-data.js", "window.NRV_DATA = " + json.dumps(public) + ";\n")
    # remove listing pages left over from entries that are now hidden or deleted
    keep = set(l["slug"] + ".html" for l in listings) | set(["pitch-a.html", "pitch-b.html", "pitch-c.html"])
    ldir = os.path.join(ROOT, "listing")
    for fn in sorted(os.listdir(ldir)):
        if fn.endswith(".html") and fn not in keep:
            os.remove(os.path.join(ldir, fn))
            print("removed stale listing/%s" % fn)
    print("Built index.html, %d county pages, %d listing pages, closed/index.html (%d closed businesses), sitemap.xml (%d URLs)."
          % (len(LOCALITIES), len(listings), n_closed, len(urls)))


if __name__ == "__main__":
    main()

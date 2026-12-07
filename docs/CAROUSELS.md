# Carousels: "Myth vs fact"

> **Facebook change (Rizky, 7 Dec 2026): no more carousels on Facebook.** TikTok carousels continue unchanged. For Facebook, the same run makes ONE single photo instead: a FIX-IT card (Rizky 7 Dec: "cara benerin perabotan rumah tangga yang rusak, 1 foto satu benda"): ONE broken household item per photo (e.g. running toilet, squeaky door hinge, dripping faucet, loose cabinet handle, clogged sink), its name + the problem as the headline, then 3-5 short numbered fix steps a homeowner can do with basic tools, plus a one-line 'call a pro if...' note; every step checked against a reliable source (manufacturer, university extension, This Old House, Family Handyman); a clear photo or 3D-style picture of that one item; never repeat an item, keep the list in state/carousels.md notes, 1080x1350 (4:5), dark Hidden In Your Home look, big readable text, no brands, no faces, no @handle. Save it as `media/carousels/<id>-<slug>/fb/tips.jpg` plus a 1-2 line FB caption with a question in `captions.md` under `## Facebook`. If no renderer exists yet, add `pipeline/tips-card.mjs` (same stack as carousel.mjs). The morning run posts it to the Facebook Page via Buffer (channel 6b0d9e318541f09ecbf7e5b4, metadata.facebook.type "post", one image asset with altText, schedulingType automatic, dueAt = TikTok carousel time + 5 min). No FB carousel and no manual FB carousel hand-off any more.

> **Revived 1 Nov 2026 (Rizky: "2 hari sekali buat konten myth vs facts di tiktok seperti yang sudah ada").** Same 7-slide TikTok photo carousel as c01-c11, **every 2 days** next to the daily 3D video. From c12:
> - **Slot:** every other day from Tue 3 Nov 2026 (c11 lawn, re-used), **9:00 AM ET** (`T09:00:00-05:00` until 8 Mar 2027) = 21:00 WIB; on a Sunday use **1:00 PM ET** because the Sunday 3D video is on TikTok at 9 AM. The 3D video stays the only video that day.
> - **Who does what:** the nightly cloud run (ROUTINE.md Step 9) researches, writes, renders and pushes the slides 1-2 days before the slot and sets the row to `ready`. The morning laptop run creates the TikTok photo post in Buffer **without asking** (Rizky, 2 Nov 2026: no approval for carousels; 7 images from the raw URLs, step 8 below), sets the row to `scheduled`, and just tells Rizky afterwards with a contact sheet + caption + slot. This replaces the manual posting of 23 Oct.
> - Theme choice follows the demand-first rule: themes people actually search ("is it true that…", "myths about…"), seasonal when it fits (November: heating, winter driving, Thanksgiving cooking). Never bust a myth that an upcoming 3D video (`state/queue-3d.md`) is about.
> - **Posting = phone notification** (Rizky, 17 Nov 2026, replaces the 4 Nov automatic mode): every carousel uses `schedulingType: "notification"`, so Buffer pings Rizky's phone at the slot and he adds a TikTok sound before posting (the API cannot attach one).
> - Closing slide: the question + "Follow for the real reason behind everyday stuff". No @handle, no hashtags (rules below still apply).
> - **Text height (Rizky, 21 Nov 2026):** the TikTok caption covered the bottom text, so `pipeline/carousel.mjs` now keeps 340 px free at the bottom of the 1080x1920 slides. Check slides 2 and 7 on the contact sheet: the last text line must end above y = 1580.

Photo carousels between the videos, decided with Rizky on 30 Sep 2026. **History:** c01 was a photo carousel. c02 (5 Oct) went out as a slideshow video with music because Rizky wanted a background track. On 6 Oct 2026 he decided to go **back to photos** from c03 on. So: no video, no music. `pipeline/slideshow.mjs` and `pipeline/music/` stay in the repo but are not used.

- **Platforms: TikTok only (photo post)** from 18 Oct 2026, **posted by hand by Rizky from 23 Oct 2026 (no Buffer; ROUTINE.md Step 2B gives him the links and caption)**. Rizky stopped Instagram carousels: they got 0 to 3 views each while TikTok carousels got about 300. Not YouTube, not Instagram.
- **When:** Monday, Wednesday, Friday at **9:00 AM ET** (`T09:00:00-04:00` in October; -05:00 from 1 Nov). That's 20:00 WIB. First one: Fri 2 Oct 2026.
- **No @handle anywhere in a carousel** (Rizky, 30 Sep 2026): not on the slides, not in the closing line, not in the captions. The slide footer shows only "Hidden In Your Home".
- **Format:** 7 slides. Slide 1 cover, slides 2–6 one myth each (MYTH struck through, then FACT and a short source line), slide 7 closing question + follow line + sources. TikTok 1080x1920 (9:16) only (Instagram 4:5 is no longer rendered). Text on the image is fine for carousels. The "no text in the middle of the screen" rule is for videos only.
- **Audience:** Americans. Casual American English, contractions, US units (°F, inches, gallons), no robotic phrasing, no em dashes, no emojis.
- **Plan and status:** `state/carousels.md`. Themes and starting notes: the same file.

## How to make one (daily run, ROUTINE.md Step 2B)

1. **Pick the theme** from the first `todo` row in `state/carousels.md`.
2. **Research 5 myths** for that theme. Every myth needs a reliable source for the fact: a government agency (DOE, EPA, USDA, FDA, FTC, CPSC), the manufacturer, a university extension, or a reputable publication (Popular Science, Consumer Reports, Snopes for myth-busts). Cut anything you can't verify. No medical or health claims. Don't bust a myth that an **upcoming** video is about (check `state/queue.md`); myths from videos that already posted are fine.
3. **Write `projects/carousels/<id>-<slug>/carousel.json`** (format: `projects/carousels/c01-energy-myths/carousel.json`). Myth line under ~90 characters, fact under ~200, source line short ("U.S. Department of Energy", "Energizer battery FAQ").
4. **Backgrounds:** one photo per slide from Pexels (`node pipeline/stock.mjs search "<query>" photo`, then download `<url>?auto=compress&cs=tinysrgb&w=1400`). Portrait if possible. No faces, no readable brand names or logos. Put them in `projects/carousels/<id>-<slug>/bg/` (don't commit them). Make a contact sheet and look at it before rendering.
5. **Render:** `node pipeline/carousel.mjs projects/carousels/<id>-<slug>/carousel.json media/carousels/<id>-<slug> tt`. Look at a contact sheet of slides 1, 2 and 7: text readable, nothing cut off, no brand names.
6. **Captions** in `projects/carousels/<id>-<slug>/captions.md`:
   - TikTok: one or two short teaser lines, **no hashtags** (Rizky, 22–23 Oct 2026).
7. **Sources** in `projects/carousels/<id>-<slug>/sources.txt` (fact → source URL, photo ids).
8. **Commit and push** to `main`. (Until 23 Oct 2026 the run then scheduled from the raw URLs; now ROUTINE.md Step 2B sends Rizky the links instead) `https://raw.githubusercontent.com/rizkyreyes/claudeuhuy/main/media/carousels/<id>-<slug>/tt/01.jpg` … `07.jpg`:
   - TikTok `6ab28e9cea19ca0bdeb5efbd`: assets = the 7 `tt` images in order, no extra metadata.
   - `mode: customScheduled`, `schedulingType: notification`, `dueAt` = the carousel slot.
   - Check the created post lists 7 image assets. If Buffer rejects the TikTok photo post, log it and tell Rizky (do not fall back to Instagram).
9. Set the row in `state/carousels.md` to `scheduled`.

**Buffer limit:** max 10 scheduled posts per channel on the free plan. Videos + carousels together must stay at **9 or fewer** on TikTok. If there's no room, the carousel waits for the next slot.

**Clean-up:** when the TikTok carousel post shows `sent` (older rows: both posts), set the row to `posted` and `git rm -r media/carousels/<id>-<slug>` (for c02, the one slideshow video: `git rm media/carousels/c02-kitchen-myths.mp4`).

**Weekly review:** judge carousels by views, likes and saves on TikTok, separately from videos. Photo carousels don't have watch time. c02 was the only slideshow video; compare it with the photo ones.

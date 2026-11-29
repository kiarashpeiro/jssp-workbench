# JSSP Workbench — Research 01: Benchmark instance data sources

Research date: 2026-11-29. All HTTP statuses / file excerpts below were actually fetched and observed on that date (raw fetches via `curl`, plus Internet Archive snapshots where a live site is broken or unreachable from this network).

---

## 1. OR-Library (J. E. Beasley, Brunel University London)

### 1.1 URLs and availability (verified 2026-11-29)

| URL | Status | Notes |
|---|---|---|
| `https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/jobshop1.txt` | **HTTP 200** | `Content-Length: 122472`, `Last-Modified: Tue, 07 Sep 2004 11:46:46 GMT`, `Content-Type: text/plain; charset=UTF-8`, 2,297 lines |
| `https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/jobshop2.txt` | **HTTP 200** | `Content-Length: 14554`, same Last-Modified, 441 lines |
| `https://people.brunel.ac.uk/~mastjjb/jeb/orlib/jobshopinfo.html` | HTTP 200 | Index page for the two files |
| `https://people.brunel.ac.uk/~mastjjb/jeb/orlib/legal.html` | HTTP 200 | Licensing (see 1.5) |

Quoted from `jobshopinfo.html`: *"There are currently two data files. The first data file is jobshop1. This data file contains 82 test instances commonly cited in the literature. The format of these test instances is described within the file. The second data file is jobshop2. This data file contains PASCAL and C code for generating job shop scheduling instances. These instances are given in 'Benchmarks for basic scheduling problems' by E. Taillard, European Journal of Operational Research 64, (1993), 278-285."*

### 1.2 jobshop1.txt file format — EXACT specification

Verbatim from the file header (lines 45–48):

```
Each instance consists of a line of description, a line containing the 
number of jobs and the number of machines, and then one line for each job,
listing the machine number and processing time for each step of the job. 
The machines are numbered starting with 0.
```

So each instance block is delimited like this (real excerpt, `ft06`, lines 167–177 of jobshop1.txt):

```
 +++++++++++++++++++++++++++++
 
 instance ft06
 
 +++++++++++++++++++++++++++++
 Fisher and Thompson 6x6 instance, alternate name (mt06)
 6 6
 2  1  0  3  1  6  3  7  5  3  4  6
 1  8  2  5  4 10  5 10  0 10  3  4
 2  5  3  4  5  8  0  9  1  1  4  7
 1  5  0  5  2  5  3  3  4  8  5  9 
 2  9  1  3  4  5  5  4  0  3  3  1
 1  3  3  3  5  9  0 10  4  4  2  1
```

Structure per block:
1. Divider line ` +++++++++++++++++++++++++++++`
2. ` instance <name>` (e.g. ` instance ft06`)
3. Divider line again
4. A free-text description line (e.g. `Fisher and Thompson 6x6 instance, alternate name (mt06)`)
5. A line with two integers: `<number_of_jobs> <number_of_machines>` (for ft06: `6 6`)
6. Exactly *jobs* lines, each with *2 × machines* integers alternating `machine_index duration machine_index duration ...`. Machines are **0-indexed**. For ft06, job 1 reads: machine 2 dur 1, machine 0 dur 3, machine 1 dur 6, machine 3 dur 7, machine 5 dur 3, machine 4 dur 6.

Second real excerpt (`la01`): header `Lawrence 10x5 instance (Table 3, instance 1); also called (setf1) or (F1)` then `10 5` then 10 job lines of 10 integers (`1 21 0 53 4 95 3 55 2 34` ...).

**Important parsing caveats (both verified in the raw bytes):**
- The header is NOT a single line of the form `name machines jobs avg_processing_time` — that popular folklore format does not match OR-Library's file. Here the instance name sits on its own ` instance <name>` line, and the numeric header is only `<jobs> <machines>` (no average processing time field).
- The free-text description lines can be wrong about size: ` instance abz7` is described as "Adams, Balas, and Zawack 15 x 20 instance" but the actual numeric header is `20 15` (20 jobs × 15 machines — confirmed: 20 job lines with 30 integers each). **Parse the numeric header, not the description.**

### 1.3 Instance families in jobshop1.txt (verified by counting the 82 ` instance <name>` marker lines)

| Family | Instances | Count | Origin (as stated in the file header) |
|---|---|---|---|
| abz | abz5–abz9 | 5 | J. Adams, E. Balas, D. Zawack (1988), *The shifting bottleneck procedure for job shop scheduling*, Management Science 34, 391-401 |
| ft | ft06, ft10, ft20 | 3 | H. Fisher, G.L. Thompson (1963), in Muth & Thompson (eds.), *Industrial Scheduling*, Prentice Hall |
| la | la01–la40 | 40 | S. Lawrence (1984), Carnegie-Mellon University |
| orb | orb01–orb10 | 10 | D. Applegate, W. Cook (1991), ORSA J. on Computing 3, 149-156 (generated in Bonn 1986) |
| swv | swv01–swv20 | 20 | R.H. Storer, S.D. Wu, R. Vaccari (1992), Management Science 38, 1495-1509 |
| yn | yn1–yn4 | 4 | T. Yamada, R. Nakano (1992), PPSN 2, North-Holland |
| **Total** | | **82** | Contributed to OR-Library by Dirk C. Mattfeld (dirk@uni-bremen.de) and Rob J.M. Vaessens (robv@win.tue.nl) |

Sizes observed on the jjvh index (section 2) agree: abz5/abz6 = 10×10, abz7–9 = 20×15, la01–05 = 10×5, la06–10 = 15×5, orb01–05 = 10×10, swv01–05 = 20×10, yn1–4 = 20×20, ft06 = 6×6, ft10 = 10×10, ft20 = 20×5.

There are **no ta or dmu instances in jobshop1.txt**.

### 1.4 jobshop2.txt — what it actually is

jobshop2.txt (441 lines, 14.5 KB) is **not a ready-made instance file**. It contains instructions plus code/seed data to *generate* the 80 Taillard instances ta01–ta80:

- Way 1: "Connect to Taillard's WWW home page directly. His address is: `http://www.idsia.ch/~eric/`" (URL now stale — see section 3).
- Way 2: Pascal procedures (`function unif`, `procedure generate_job_shop`, `write_problem`) taken from the 1993 EJOR paper, plus a seed table headed `Time seed,  Machine seed, instance`, grouped by size:
  - `15 jobs 15 machines` → ta01–ta10
  - `20 jobs 15 machines` → ta11–ta20
  - `20 jobs 20 machines` → ta21–ta30
  - `30 jobs 15 machines` → ta31–ta40
  - `30 jobs 20 machines` → ta41–ta50
  - `50 jobs 15 machines` → ta51–ta60
  - `50 jobs 20 machines` → ta61–ta70
  - `100 jobs 20 machines` → ta71–ta80
  (e.g. ta01: time seed `840612802`, machine seed `398197754`; durations are uniform 1–99, machine order shuffled Fisher–Yates style.)
- Way 3: an equivalent C program (`struct problem S[]`, `generate_job_shop(i)`, `write_problem(i)`).

Consequence: for a benchmark hub, take ta01–ta080 from Taillard's site (section 3) rather than re-running the generator, and note the naming equivalence ta01 = ta001 … ta80 = ta080 used in the literature.

### 1.5 Licensing / attribution (verified)

`legal.html` states verbatim: *"All of the material available from OR-Library is freely available for use. As such the MIT licence, reproduced below, applies: Copyright (c) (2010) (J E Beasley}"* followed by the full MIT license text (retain the copyright + permission notice in copies; software provided "AS IS" without warranty).

Attribution practice: cite J.E. Beasley's OR-Library and keep the per-family source references that are embedded in the jobshop1.txt header (section 1.3).

---

## 2. jobshop.jjvh.nl

### 2.1 Live status (verified 2026-11-29)

- `http://jobshop.jjvh.nl/` and `/index.php` return **HTTP 200 but the backend is broken**: the response body (103 bytes) is a PHP error string: `Could not connect: Can't connect to local MySQL server through socket '/var/run/mysqld/mysqld.sock' (2)`. Server banner: `Apache/2.2.16 (Debian)`. `/index.html` → 404.
- HTTPS fails (TLS handshake reset, curl exit 35) — the site is **HTTP-only**.
- Everything below was therefore verified through Internet Archive captures of the original pages.

### 2.2 What the site hosts (from archived pages)

`http://web.archive.org/web/20220619153020id_/http://jobshop.jjvh.nl/index.php` (captured 2022-06-19, 309 KB) contains a full table of **242 instances** in 8 categories (`index.php?cat_id=1..8`): abz (5), ft (3), la (40), orb (10), swv (20), yn (4), ta (80), dmu (80, Demirkol–Mehta–Uzsoy set; dmu01–dmu80). Per instance it lists: name, jobs, machines, lower bound (+ reference + year), best-known upper bound / makespan (+ reference + year), and a count of enumerated optimal solutions. The `explanation.php` page states: *"There are two input file definitions per instance shown on this page, first the most widely used specification and second the specification used by Taillard [52]"* — every instance is shown and downloadable in both formats, and many instances additionally have complete enumerated optimal-solution sets (e.g. abz5: "Found 480 different optimal solutions, which proved to be all optimal solutions"), downloadable as operation-order text files.

### 2.3 URL patterns (extracted from the archived HTML)

| Resource | Pattern | Example |
|---|---|---|
| Instance detail (specs, bounds, solutions) | `http://jobshop.jjvh.nl/instance.php?instance_id=<N>` | `instance.php?instance_id=1` = abz5 |
| Instance file, OR-Lib style | `http://jobshop.jjvh.nl/specification_file.php?instance_id=<N>&specification=standard` | abz5 |
| Instance file, Taillard style | `http://jobshop.jjvh.nl/specification_file.php?instance_id=<N>&specification=taillard` | abz5 |
| Bulk instance zip per category | `http://jobshop.jjvh.nl/specification_zip.php?catagory_id=<N>` (sic — "catagory") | catagory_id=2 = ft |
| Solution pages / files | `solutions.php?instance_id=<N>`, `solutions_file.php`, `solutions_zip.php`, `solutions_pages.php?instance_id=<N>` | |
| Categories | `index.php?cat_id=1..8` (1=abz, 2=ft, 3=la, 4=orb, 5=swv, 6=yn, 7=ta, 8=dmu) | |

Instance-ID map (verified from the archived menu): abz5=1, abz6=2, ft06=6, ft10=7, ft20=8, la01–la10=10–19, orb01–orb05=50–54, swv01–swv05=60–64, yn01–yn04=80–83, ta01–ta10=84–93 (ta01–ta80=84–163).

The site is by "jjvh" = **Jelke J. van Hoorn** (his dissertation is reference [26] on the site). No license statement was found anywhere on the archived pages — cite the site and the per-instance paper references when using its data.

### 2.4 Working archive URLs used for this report

- Index (all 242 instances + bounds + refs): `http://web.archive.org/web/20220619153020id_/http://jobshop.jjvh.nl/index.php`
- Example instance page (abz5, shows "Optimal value 1234"): `http://web.archive.org/web/20240807052552id_/http://jobshop.jjvh.nl/instance.php?instance_id=1`
- Explanation page: `http://web.archive.org/web/20220303094702id_/http://jobshop.jjvh.nl/explanation.php`

Caution: jjvh snapshots from Nov 2024 onward capture the broken MySQL error page; use 2022 / Aug-2024 captures. Also note the site's own "optimal" flags are not always consistent with Taillard's bounds file (e.g. jjvh marks ta11 = 1357 "optimal" while Taillard's `best_lb_up.txt` lists ta11 as range 1323–1357), so treat jjvh flags as one source among several.

---

## 3. Taillard's benchmark site

### 3.1 Site status and canonical URLs (verified 2026-11-29)

- The URLs mentioned in the research brief — `https://wpc.unine.ch/christophe/taillard/` and `https://www.christophetaillard.ch/` — **could not be reached and do not appear to exist** (DNS/connection failures from multiple network paths; a web search finds no such site; there is no "Christophe Taillard" at UniNE).
- The canonical official site is **Éric Taillard's page at HEIG-VD**: `http://mistic.heig-vd.ch/taillard/` — fetched LIVE through a reader service; the page footer reads "Last revision : 2024.12.14". Direct raw HTTP from this research sandbox was blocked (curl exit 52/6; WebFetch TLS reset), but Internet Archive captures (latest bounds file capture 2025-06-12) confirm the structure below.

Structure (from the live page and the archived problem page `.../problemes.dir/ordonnancement.dir/ordonnancement.html`):

- Flow shop sequencing: `flowshop.dir/best_lb_up.txt` (summary of bounds), `flowshop.dir/tai20_5.txt` … `tai500_20.txt`
- **Job shop scheduling**: `jobshop.dir/best_lb_up.txt` ("Summary of best known lower and upper bounds of Taillard's instances") and the instance files:
  - `jobshop.dir/tai15_15.txt` = ta01–ta10 (15×15)
  - `jobshop.dir/tai20_15.txt` = ta11–ta20 (20×15)
  - `jobshop.dir/tai20_20.txt` = ta21–ta30 (20×20)
  - `jobshop.dir/tai30_15.txt` = ta31–ta40 (30×15)
  - `jobshop.dir/tai30_20.txt` = ta41–ta50 (30×20)
  - `jobshop.dir/tai50_15.txt` = ta51–ta60 (50×15)
  - `jobshop.dir/tai50_20.txt` = ta61–ta70 (50×20)
  - `jobshop.dir/tai100_20.txt` = ta71–ta80 (100×20)
- Open shop scheduling: `openshop.dir/...`

Full base URLs:
- `http://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/jobshop.dir/tai15_15.txt` (…and tai20_15, tai20_20, tai30_15, tai30_20, tai50_15, tai50_20, tai100_20)
- `http://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/jobshop.dir/best_lb_up.txt`

Verified archive captures:
- `http://web.archive.org/web/20100403211525id_/http://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/jobshop.dir/tai15_15.txt` (HTTP 200, 15,700 bytes, 10 instances)
- `http://web.archive.org/web/20250612154057id_/http://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/jobshop.dir/best_lb_up.txt` (HTTP 200, 104,559 bytes — newest capture; latest content update "17.06.2013 including Yuichi Nagata and Isao Ono new upper bounds")
- older capture `http://web.archive.org/web/20100706073132id_/...best_lb_up.txt` (HTTP 200)

### 3.2 Taillard instance file format — EXACT specification

Verbatim beginning of `tai15_15.txt` (first instance = ta01):

```
Nb of jobs, Nb of Machines, Time seed, Machine seed, Upper bound, Lower bound
        15        15  840612802  398197754      1231      1005
Times
 94 66 10 53 26 15 65 82 10 27 93 92 96 70 83
 74 31 88 51 57 78  8  7 91 79 18 51 18 99 33
 ...
Machines
  7 13  5  8  4  3 11 12  9 15 10 14  6  1  2
  5  6  8 15 14  9 12 10  7 11  1  4 13  2  3
 ...
```

Format rules (observed in the file):
1. Header line: `Nb of jobs, Nb of Machines, Time seed, Machine seed, Upper bound, Lower bound` followed by one line with those six values. (Note: "Time seed / Machine seed", not "time unit"; the Upper bound column holds the best-known makespan, Lower bound the best lower bound.)
2. `Times` section: *jobs* rows × *machines* columns of integer processing durations.
3. `Machines` section: *jobs* rows × *machines* columns of machine indices — **1-based** (values 1..m; each row is a permutation) — in contrast to OR-Library's 0-based machine numbering.
4. Each `tai<jobs>_<machines>.txt` file contains the 10 instances of that size group concatenated (10 "Nb of jobs" headers counted in tai15_15.txt).

The seeds match OR-Library jobshop2.txt's data table exactly (ta01: 840612802 / 398197754), confirming ta01 = tai15_15.txt instance #1.

### 3.3 The BKS table (`best_lb_up.txt`)

Plain-text table: *"Best lower and upper bounds known, from OR-Lib (27.10.97)"* with dated update lines (… "Update 23.11.05 including Zhang new upper bounds", "Update 29.10.09/23.11.09 including Nasiri and Kianfar new upper bounds", "Update 31.10.2011 including Gonçalves & Resende new upper bounds and Gharbi & Labidi new lower bounds", "Update 17.06.2013 including Yuichi Nagata and Isao Ono new upper bounds"). Instances are grouped in fives (`ta01-05`, `ta06-10`, …); each cell holds a single value when LB = UB (proven optimal) or an `LB-UB` range otherwise, with letter codes underneath citing who established the LB/UB (legend at the end of the file: Ta1 = Taillard, NS/NSb/… = Nowicki & Smutnicki variants, B = Brinkkoetter, VA = Vaessens, S = Schilham, BFW = Beck/Feng/Watson, ZLGR = Zhang/Li/Guan/Rao, etc.).

### 3.4 Attribution

Instances originate from: É. Taillard, *Benchmarks for basic scheduling problems*, European Journal of Operational Research 64(2), 278-285, 1993, doi:10.1016/0377-2217(93)90182-M. No explicit data-file license is posted on the site; the code pages on the same site state "Academic use only. Copyright: E. Taillard 2023/2024". Standard practice (also how OR-Library and jjvh reference the set) is to cite the EJOR 1993 paper and the site when redistributing.

---

## 4. Verified best-known makespans (BKS)

All values below were read from the cited pages (not from memory). `jjvh` = archived index page (section 2.4); `Taillard` = `best_lb_up.txt` captures (section 3.1). "Opt." = LB = UB on the cited page.

| Instance | Size (J×M) | BKS (UB) | Status on page | Source URL(s) |
|---|---|---|---|---|
| ft06 | 6×6 | **55** | Opt. | jjvh index (LB=UB 55, ref [20] Florian/Trepant/McMahon); Taillard n/a |
| ft10 | 10×10 | **930** | Opt. | jjvh index (LB 930 ref [11] Carlier & Pinson 1986; UB 930 ref [31] Lageweg 1984) |
| ft20 | 20×5 | **1165** | Opt. | jjvh index (ref [35] McMahon & Florian) |
| abz5 | 10×10 | **1234** | Opt. | jjvh index + jjvh instance page (`Optimal value 1234`), ref [4] Applegate & Cook |
| abz6 | 10×10 | **943** | Opt. | jjvh index (LB [4], UB [3] Adams/Balas/Zawack) |
| la01 | 10×5 | **666** | Opt. | jjvh index (ref [3]) |
| la02 | 10×5 | **655** | Opt. | jjvh index (LB [3], UB [34] Matsuo/Suh/Sullivan) |
| la03 | 10×5 | **597** | Opt. | jjvh index + jjvh instance page 12 (LB [4], UB [34]) |
| la04 | 10×5 | **590** | Opt. | jjvh index (LB [4], UB [34]) |
| la05 | 10×5 | **593** | Opt. | jjvh index + instance page 14 (ref [3]) |
| la06 | 15×5 | **926** | Opt. | jjvh index (ref [3]) |
| la07 | 15×5 | **890** | Opt. | jjvh index (ref [3]) |
| la08 | 15×5 | **863** | Opt. | jjvh index (ref [3]) |
| la09 | 15×5 | **951** | Opt. | jjvh index (ref [3]) |
| la10 | 15×5 | **958** | Opt. | jjvh index (LB [3], UB [34]) |
| orb01 | 10×10 | **1059** | Opt. | jjvh index (ref [4]) |
| orb02 | 10×10 | **888** | Opt. | jjvh index (ref [4]) |
| orb03 | 10×10 | **1005** | Opt. | jjvh index (ref [4]) |
| orb04 | 10×10 | **1005** | Opt. | jjvh index (ref [4]) |
| orb05 | 10×10 | **887** | Opt. | jjvh index (ref [4]) |
| swv01 | 20×10 | **1407** | Opt. | jjvh index (ref [33] P.D. Martin) |
| swv02 | 20×10 | **1475** | Opt. | jjvh index (ref [33]) |
| swv03 | 20×10 | **1398** | Opt. | jjvh index (LB [9] Brinkkötter & Brucker, UB [58] Vaessens 1996 "Addition to the OR-Library") |
| swv04 | 20×10 | **1464** | Opt. | jjvh index (ref [61] Vilím/Laborie/Shaw 2015) |
| swv05 | 20×10 | **1424** | Opt. | jjvh index (ref [33]) |
| yn1 | 20×20 | **884** | Opt. (as marked by jjvh) | jjvh index (LB 884 ref [29] Koshimura et al. 2010; UB 884 ref [65] Zhang et al. 2008) |
| yn2 | 20×20 | **904** (LB 870) | Open gap | jjvh index (LB ref [9] 2001; UB ref [23] Gonçalves & Resende 2014) |
| yn3 | 20×20 | **892** (LB 859) | Open gap | jjvh index (LB ref [61] 2015; UB ref [41] Nowicki & Smutnicki 2005) |
| ta01 | 15×15 | **1231** | LB=UB | Taillard best_lb_up.txt (ta01-05 row: 1231, 1244, 1218, 1175, 1224); identical values marked OPT on jjvh (ta01–ta10) |
| ta02 | 15×15 | **1244** | LB=UB | same two sources |
| ta03 | 15×15 | **1218** | LB=UB | same two sources |
| ta04 | 15×15 | **1175** | LB=UB | same two sources |
| ta05 | 15×15 | **1224** | LB=UB | same two sources |
| ta06 | 15×15 | **1238** | LB=UB | Taillard (ta06-10 row: 1238, 1227, 1217, 1274, 1241); jjvh OPT |
| ta07 | 15×15 | **1227** | LB=UB | same two sources |
| ta08 | 15×15 | **1217** | LB=UB | same two sources |
| ta09 | 15×15 | **1274** | LB=UB | same two sources |
| ta10 | 15×15 | **1241** | LB=UB | same two sources |

Source URLs behind the shorthand:
- jjvh index (all ft/abz/la/orb/swv/yn values): `http://web.archive.org/web/20220619153020id_/http://jobshop.jjvh.nl/index.php`
- jjvh abz5 page (cross-check): `http://web.archive.org/web/20240807052552id_/http://jobshop.jjvh.nl/instance.php?instance_id=1`
- Taillard ta01–ta10: `http://web.archive.org/web/20250612154057id_/http://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/jobshop.dir/best_lb_up.txt` (live: `http://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/jobshop.dir/best_lb_up.txt`)

Notes: ta01 = ta001, ta02 = ta002, … (naming equivalence across sources). yn4 (not requested): jjvh shows LB 929 (ref [61]). swv06 example of an open instance: LB 1630 / UB 1671 on the same jjvh page.

---

## 5. Licensing / attribution summary

| Source | License / requirement |
|---|---|
| OR-Library (jobshop1.txt, jobshop2.txt) | Explicit MIT license (J.E. Beasley, 2010) — free use incl. redistribution; retain copyright + permission notice. Keep the per-family academic references embedded in jobshop1.txt's header. |
| Taillard instances (mistic.heig-vd.ch) | No explicit data-file license posted; cite É. Taillard, EJOR 64 (1993) 278-285, doi:10.1016/0377-2217(93)90182-M, and credit his site. Site code pages are "Academic use only, Copyright E. Taillard". |
| jobshop.jjvh.nl | No license statement found on archived pages; operated by Jelke J. van Hoorn. Cite the site + the per-instance references it lists (its BKS provenance: Adams/Balas/Zawack, Applegate/Cook, Carlier/Pinson, Nowicki/Smutnicki, Vilím/Laborie/Shaw, Zhang et al., etc.). Site currently broken (2026-11-29); data available via Internet Archive. |
| dmu01–dmu80 (hosted only on jjvh) | From Demirkol, Mehta, Uzsoy, *Benchmarks for shop scheduling algorithms*, EJOR (1998) — cite that paper if used. |

---

## Caveats and gotchas

1. `wpc.unine.ch/christophe/taillard/` and `www.christophetaillard.ch` are dead ends — the live official Taillard site is `http://mistic.heig-vd.ch/taillard/`.
2. jobshop.jjvh.nl is HTTP-only and its MySQL backend is down as of 2026-11-29; plan the hub's downloader with Wayback fallbacks.
3. OR-Library jobshop1.txt headers: ` instance <name>` block + description line + `<jobs> <machines>`; do not expect a `name machines jobs avg` line; do not trust description-text sizes (abz7–9 say "15 x 20" but are 20×15).
4. Machine indices: 0-based in OR-Lib format, 1-based in Taillard format.
5. OR-Library jobshop2.txt does not contain instances — only the Taillard generator + seeds; fetch tai files directly from Taillard's site.
6. jjvh "optimal" flags can disagree with Taillard's bounds (ta11 example); always carry provenance per BKS value.

## Actionable summary

- OR-Library verified live (HTTP 200, 2026-11-29): `.../orlib/files/jobshop1.txt` (122,472 B, 82 instances: abz5–9, ft06/10/20, la01–40, orb01–10, swv01–20, yn1–4) and `.../orlib/files/jobshop2.txt` (14,554 B — only the Taillard generator + seeds, no ready instances).
- jobshop1.txt format: ` instance <name>` divider, description line, `<jobs> <machines>` header, then one line per job with 0-based `machine duration` pairs; parse the numeric header (description text can misstate sizes, e.g. abz7 "15 x 20" is really 20×15).
- jobshop.jjvh.nl hosts 242 instances (abz/ft/la/orb/swv/yn/ta/dmu) with BKS + provenance and downloadable `specification_file.php?instance_id=N&specification=standard|taillard`; but it is HTTP-only and its backend is currently broken (MySQL error) — use Wayback captures (`web.archive.org/web/20220619153020id_/http://jobshop.jjvh.nl/index.php`).
- Taillard's real official site is `http://mistic.heig-vd.ch/taillard/` (the brief's `wpc.unine.ch/christophe/...` and `christophetaillard.ch` don't exist); jobshop files live at `.../ordonnancement.dir/jobshop.dir/tai15_15.txt … tai100_20.txt` (10 instances per size file = ta01–ta80).
- Taillard file format: header `Nb of jobs, Nb of Machines, Time seed, Machine seed, Upper bound, Lower bound`, then `Times` matrix, then `Machines` matrix (machine indices are 1-based here vs 0-based in OR-Lib).
- Taillard's BKS table is `jobshop.dir/best_lb_up.txt` (updates through 17.06.2013); newest verified capture 2025-06-12.
- Verified BKS (all LB=UB unless noted): ft06=55, ft10=930, ft20=1165, abz5=1234, abz6=943, la01–05=666/655/597/590/593, la06–10=926/890/863/951/958, orb01–05=1059/888/1005/1005/887, swv01–05=1407/1475/1398/1464/1424 (jjvh archive); yn1=884 (opt. per jjvh), yn2=904 (LB 870), yn3=892 (LB 859) — open gaps.
- Verified ta01–ta10 (both Taillard and jjvh agree): 1231, 1244, 1218, 1175, 1224, 1238, 1227, 1217, 1274, 1241.
- Licensing: OR-Library = explicit MIT license (Beasley 2010); Taillard = no data license, cite EJOR 64 (1993) 278-285; jjvh = no license found, cite site + its per-instance references; dmu instances = Demirkol/Mehta/Uzsoy EJOR 1998.
- Recommend the hub ship instance data with per-value BKS provenance URLs and a Taillard↔OR-Lib naming/numbering crosswalk (ta01=ta001; OR-Lib has no ta/dmu).

# Input data

`flood_frequency_pipeline.py` starts from two annual series of one gauging
station, one value per hydrological year:

- the annual maximum of the **daily-mean** discharge (Q_d), and
- the annual maximum of the **instantaneous** discharge (Q_i).

Stage 1 reads them. Put the two files in this folder and name them in the site
configuration (`inputs.qd_file` and `inputs.qi_file`).

## The files of the worked example

The worked example is gauging station 3231, río Alberche at Navaluenga (Tagus
basin, Spain). Its two files are in this folder. They are exports from the
viewer of the monitoring networks of the Spanish Ministry for the Ecological
Transition and the Demographic Challenge (MITECO), tool *Aforos*, downloaded
on 27 December 2026:
<https://gis.miteco.gob.es/web/redes-seguimiento/index.html?herramienta=Aforos>

Fuente: «© Ministerio para la Transición Ecológica y el Reto Demográfico».

The files are as downloaded, byte for byte; nothing in them was edited. They
are not under the licence of the code: the terms are the Ministry's (below).

| File | Series | Data rows | Bytes | SHA-256 |
| --- | --- | ---: | ---: | --- |
| `Caudal_Maximo_Medio_Diario_Navaluenga.xml` | annual maximum daily-mean discharge, Q_d | 48 | 19,883 | `60f007dd48a4f4da930fd1999ba996b0d1e4e8887cbbea2ac13a684393ad4bc2` |
| `Caudal_Maximo_Instantaneo_Navaluenga.xml` | annual maximum instantaneous discharge, Q_i | 48 | 19,790 | `9e82dd9cfe634005b5720f03f415a05972a7af3878db55ca792b272125a9c391` |

Both hold station 3231 and the hydrological years 1973-1974 to 2020-2021. The
results listed in `README.md` are those of these two files. To see whether the
files that you have are the same, byte for byte, give this command in the folder that holds
the script:

```bash
python -c "import hashlib, sys; [print(hashlib.sha256(open(f, 'rb').read()).hexdigest(), f) for f in sys.argv[1:]]" data/Caudal_Maximo_Medio_Diario_Navaluenga.xml data/Caudal_Maximo_Instantaneo_Navaluenga.xml
```

Stage 1 also writes the SHA-256 of the two files that it read at the head of
its log (`logs/1_reconstruct_peaks.log`). Files with another checksum are read
all the same: a later export, or a copy saved with other line endings, may hold
the same values. If the source has revised or extended the series since, the
results differ from those of the README.

## Source and terms of use

The Anuario de Aforos publishes the data of the official gauging network (Red
Integrada de Estaciones de Aforos, SAIH-ROEA). The river-basin authorities
supply the data and the Centro de Estudios Hidrográficos of CEDEX validates
them. The series can be obtained from these sources:

- **MITECO, viewer of the monitoring networks, tool *Aforos***, the source of
  the two files of this folder:
  <https://gis.miteco.gob.es/web/redes-seguimiento/index.html?herramienta=Aforos>
- **CEDEX, Anuario de aforos**, the web application of the Centro de Estudios
  Hidrográficos. The page of a station lists, by hydrological year, the annual
  maximum daily-mean discharge (Qc) and the annual maximum instantaneous
  discharge (Qci).
- **MITECO, Sistema de Información del Anuario de Aforos.** The whole database
  as CSV or Access files, the description of its tables and a map viewer:
  <https://www.miteco.gob.es/es/agua/temas/evaluacion-de-los-recursos-hidricos/sistema-informacion-anuario-aforos.html>
- **MITECO, downloads of the Anuario de Aforos.** The table of the Anuario
  2020-21, with data up to the hydrological year 2020-2021:
  <https://www.miteco.gob.es/es/cartografia-y-sig/ide/descargas/agua/anuario-de-aforos.html>

The terms are those of each source, and they are not the same. As they read in
December 2026:

- The download page of MITECO lets the information be used freely and at no
  cost, provided that the Ministry is named as its author and owner with this
  credit: Fuente: «© Ministerio para la Transición Ecológica y el Reto
  Demográfico».
- The legal notice of MITECO
  (<https://www.miteco.gob.es/es/atencion-al-ciudadano/aviso-legal.html>) lets
  the information of its site be used, in whole or in part, provided that the
  source is cited, that the date of update and the conditions of reuse are not
  altered, and that no support of the administration is suggested.
- The legal notice of the CEDEX website (<https://www.cedex.es/aviso-legal>)
  allows private copies only, which may not be passed on to third parties or
  placed on servers connected to networks.

Read the terms at the source that you use, and credit the source as it asks in
whatever you publish from the data.

The two files of this folder come from MITECO's viewer and are passed on under
the Ministry's two notices above: the source is named with the credit that it
asks for, the files are unaltered, and their place in this repository does not
mean that the Ministry or any other public body takes part in, sponsors or
supports this work. Anyone who passes them on is bound by the same terms.

## Formats that stage 1 reads (`inputs.format`)

**`cedex_spreadsheetml`** (the default). A Microsoft SpreadsheetML 2003 file,
which is XML that Excel opens, as exported for the worked example: one sheet
with a title row, the columns `Estación`, `Año`, `Fecha` and `Caudal m3/s`, and
one row per hydrological year, labelled `1973-1974`. Numbers are in Spanish
notation, with a point for thousands and a comma for decimals. A value followed
by `*` is provisional at the source. `- -` or `-` stands for a missing entry.
When a file holds several stations, only the rows of `station.code` are used.

**`csv`**. One text file of two columns for each series: the year in which the
hydrological year starts, and the value in m³/s.

```text
year,value
1990,
1991,152.4
1992,87.0
```

(The values above are invented, to show the layout.) The delimiter may be a
comma, a semicolon or a tab, with or without a header row. With a semicolon or
a tab a decimal comma is accepted, and a label such as `1974-75` is read as
1974. `station.code` is not needed.

List every gauged year in both files and leave the value empty where there is
no record, as for 1990 above (`NA` and `-` are read as empty too). A year that
is in neither file is not counted as a gauged year without a record, and the
frequency analysis changes.

Tested on the worked example: its two series written as two-column files in
this way give the same reconstructed series and the same two tables of the
frequency analysis as the SpreadsheetML files, byte for byte. The stage-1
tables then lack what a two-column file does not carry: the dates of the peaks
and the check on the value that the source marks as provisional.

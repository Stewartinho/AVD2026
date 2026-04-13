#set page(
  paper: "a4",
  margin: (top: 2.2cm, bottom: 2.2cm, left: 2.4cm, right: 2.4cm)
)

#set text(
  font: "Libertinus Serif",
  size: 11pt
)

#set par(
  justify: true,
  leading: 0.65em,
)

#set heading(numbering: "1.")

#show heading: it => [
  #v(1.3em)
  #it
  #v(0.5em)
]

#let titleblock(
  title,
  university,
  authors,
  date
) = align(center)[
  #text(size: 18pt, weight: "bold")[#title]
  #v(0.6em)
  #text(size: 11pt, weight: "medium")[#university]
  #v(0.3em)
  #text(size: 10pt)[#authors]
  #v(0.3em)
  #text(size: 9pt)[#date]
]

#v(1fr)  // <-- Substituído aqui
#titleblock(
  [Visualization and Analysis of Formula 1 Data],
  [Universidade de Coimbra],
  [
    Luís Barata — uc2022217172\@student.uc.pt \
    Vasco Costa — uc2018281056\@student.uc.pt
  ],
  [April 4, 2026]
)
#v(1fr)  // <-- Substituído aqui

#pagebreak()

#text(size: 14pt, weight: "bold")[Table of Contents]
#outline()  // ToC

#pagebreak()

= Introduction

The project involves the development of a web-based platform with interactive dashboards designed to present and analyze 
Formula One data. The analysis will primarily focus on recent seasons, which provide more comprehensive telemetry and performance 
data, though historical data may also be included to provide context. Older seasons typically lack the level of detail required 
for deeper analytical studies.

The primary target audience for this platform is the global community of Formula One fans. In recent years, interest in sports analytics 
among fans and spectators has grown significantly. This trend is evident across many sports and is partly driven by the increasing 
accessibility of data and the popularity of analytical tools and sports-related statistics.

The main motivation behind this project is to address the current limitations of analytical tools available to Formula One enthusiasts 
and professionals, including journalists. 
Despite the growth in fan numbers and access to data over the past decade, 
existing tools often lack intuitiveness and clarity. Our platform aims to provide a 
comprehensive and user-friendly solution to these challenges.

== Related Work 

The development of our dashboard was inspired by existing online platforms of the same nature, including the 
clutter of information often present.

Several existing platforms and community projects already explore Formula One data. 
For example, websites such as https://f1stats.com provide statistical insights into race results and historical performance. 
Additionally, community-driven projects such as https://github.com/IAmTomShaw/f1-race-replay demonstrate how open data 
can be used to recreate race events and analyze racing dynamics.

#figure(
  grid(
    columns: (1fr, 1fr),
    gutter: 1.2em,

    [
      #image("imagem1f1stats.png", width: 100%)
      #align(center)[(a) F1 Stats platform]
    ],

    [
      #image("imagem2seasonperformance.png", width: 100%)
      #align(center)[(b) Season performance]
    ],

    [
      #image("imagem3raceperformance.png", width: 100%)
      #align(center)[(c) Race performance]
    ],
  ),
  caption: [Examples of existing Formula One analytics platforms and their interface complexity.]
)
== Requirements

With this project, we aim to answer the following questions: 
-	Is F1 becoming more predictable?
-	How does strategy affect race outcome?
-	Which circuits allow for comebacks?
-	How does tyre degradation vary by track?
-	How do pit stop strategies impact the race position?
-	What is the “overtaking difficulty” by circuit?
-	Can drivers be clustered by racing style?
Specific design requirements are yet to be determined, besides the ability to filter results by year, driver, team, circuit and/or event.

= Data 
The data utilized to in our project was extracted from the “Open F1” api (https://openf1.org/) through a 
script of our own making, which collected more than 29 Gb of data and published on 
Kaggle (https://www.kaggle.com/datasets/luisbarata/f1-2025-season-data).
The raw data was separated into 6 csv files labelled: “car_data”, “laps”, “position_data”, “results”, “telemetry” and “weather”. 
These files were created before the first race of the 2026 season (8th of March) so all the information relates with Grands Prix from 2023 to 2025. 
The files with information about the cars, position and telemetry contain the most information, each taking up several Gigabytes.
As such, all the data is tabular and most of information can be found in the largest file, “telemetry”. 
It contains 22 columns with 61.8 million entries, which include information about the event, driver, position, time, car characteristics (rpm, speed, gear, throttle, brake and DRS (drag reduction system)).
The other files increase the number of columns to 121 (59 string, 34 decimal, 17 integer, 17 other) and 
contains information such as a driver’s broadcast name, team colour, lap time, and the time to get in and 
out of the pits.

== Exploratory Data Analysis

In the Exploratory Data Analysis (EDA), our goal was to explore how the data extracted from the API (stored in pickle 
files) can be represented and visualized. Below are examples of visualizations that illustrate potential uses of this data. 
We did not perform outlier detection or any other form of data cleaning, 
as the dataset is sourced directly from the API and is assumed to be reliable.

#grid(
  columns: (1fr, 1fr),
  gutter: 1em,

  [
    #figure(
      image("plots/01_weather.png", width: 100%),
      caption: [Weather metrics.]
    )
  ],

  [
    #figure(
      image("plots/02_speed_traces.png", width: 100%),
      caption: [Speed traces.]
    )
  ],

  [
    #figure(
      image("plots/05_track_map.png", width: 100%),
      caption: [Track map.]
    )
  ],

  [
    #figure(
      image("plots/06_lap_times.png", width: 100%),
      caption: [Lap times.]
    )
  ],

  [
    #figure(
      image("plots/07_drs_usage.png", width: 100%),
      caption: [DRS usage.]
    )
  ],

  [
    #figure(
      image("plots/08_race_control.png", width: 100%),
      caption: [Race control messages.]
    )
  ],
)
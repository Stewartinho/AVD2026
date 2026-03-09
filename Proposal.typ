#set page(
  paper: "a4",
  margin: (x: 1.8cm, y:1.5cm))

#set heading(numbering: "1.")

#set text(
  font: "New Computer Modern",
  size: 10pt
)

#set par(
  justify: true,
  leading: 0.52em,
)

#show title: set align(center)

#title[AVD: REPORT]

#grid(
  columns: (1fr, 1fr),
  align(center)[
    Luís Barata \
    Universidade de Coimbra \
    2022217172
  ],
  align(center)[
    Vasco Costa \
    Universidade de Coimbra \
    3.14
  ]
)

= Introduction

Formula One (F1) is widely regarded as the most watched motorsport in the world and ranks among the most globally followed sports. With races and fan communities distributed across multiple continents, the sport attracts a vast international audience. However, despite its popularity, F1 is also subject to significant criticism and skepticism.

A common criticism is that the sport is highly predictable, with the best-performing car often determining the outcome of a race. This perception leads some spectators to argue that the competition lacks uncertainty and, consequently, excitement.

While such a claim may appear reasonable from the perspective of a casual sports viewer, it often overlooks a fundamental aspect of Formula One: the sport is also an engineering competition. Each team employs large groups of engineers and technical specialists whose primary objective is to design and develop the most competitive car possible within the regulatory constraints. Nevertheless, this raises an important question: to what extent can the driver influence race outcomes in a sport where technological performance plays such a central role?

This question forms the core motivation of the present project. Our work focuses on the analysis of Formula One data in order to explore the relationship between driver performance and car performance. The project was selected due to a shared interest in sports within the team—while one of the authors is already an F1 enthusiast, the other has limited familiarity with the sport. Through this project, we aim not only to analyze the sport from a data-driven perspective but also to better understand the factors that shape competition in Formula One.

= Proposal
== Target Audience and Related Work

The project will consist of a web-based platform featuring interactive dashboards that present and analyze Formula One data. The analysis will primarily focus on recent seasons, as these provide more comprehensive telemetry and performance data. Historical data may also be included to provide context, although older seasons typically lack the level of detail required for deeper analytical studies.

The primary target audience for this platform is the global community of Formula One fans. In recent years, interest in sports analytics among fans and spectators has grown significantly. This trend is observable across many sports and is partly driven by the increasing accessibility of data and the popularity of analytical tools and sports-related statistics.

Several existing platforms and community projects already explore Formula One data. For example, websites such as https://f1stats.com provide statistical insights into race results and historical performance. Additionally, community-driven projects such as https://github.com/IAmTomShaw/f1-race-replay demonstrate how open data can be used to recreate race events and analyze racing dynamics.

These projects served as inspiration for our work. Our goal is to build a platform that not only presents interesting data about Formula One but also addresses certain limitations of existing tools by offering more intuitive visualizations and analytical perspectives that may be valuable to fans and newcomers alike.


=== Core Questions:
- Is F1 becoming more predictable? 
- How does strategy affect race outcome? 
- Which circuits allow comebacks? 
- How does tyre degradation vary by track?
- How do pit stop strategies impact race position?
- What is overtaking difficulty by circuit?
- Can we cluster drivers by racing style


Views:

1. Competitive balance over seasons (entropy index)
2. Position change Sankey per race
3. Strategy impact scatter with linking
4. Circuit clustering map
5. Driver consistency density plots


People who:

- Care about lap pace degradation
- Want strategy insights


1 & 2 weeks




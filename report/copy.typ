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
  authors,
  date,
) = align(center)[
  #text(size: 18pt, weight: "bold")[#title]
  \v(0.6em)

  #text(size: 10pt, fill: gray)[#authors]
  \v(0.3em)

  #text(size: 9pt, fill: gray)[#date]
  \v(1.2em)
]

#titleblock(
  [Formula 1 Data Visualization and Analysis],
  [Luís Barata — Universidade de Coimbra \\
   Vasco Costa — Universidade de Coimbra],
  [April 4, 2026]
)

= Abstract

Your abstract here...

= Introduction

Your content...
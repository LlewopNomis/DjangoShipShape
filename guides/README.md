# Guides

Step-by-step write-ups of maintenance jobs, done and documented on a real boat.
Each guide is a Markdown file in this folder. The ShipShape app shows them under
**Guides**: it links part numbers and figure references to the parts catalogue,
and "Start job" turns a guide's parts table into a job.

## Writing a guide

Start the file with front matter (name the file in lowercase-with-dashes):

```
---
title: Short title of the job
model: 4JH3E
summary: One line for the guide list.
tags: [cooling, flush]
---
```

- `model` is the catalog's model code. Equipment with that catalog lists the
  guide, and part numbers / "Fig. N" references link into that catalogue.
- A `## Parts` table with `Part no.` and (optionally) `Qty` columns becomes the
  part requirements when you start a job from the guide.
- `- [ ]` lines show as tickboxes.
- Start each guide with the short disclaimer and link it to the one below.

## Disclaimer

These guides are personal notes, written by a boat owner and shared as is, for
information only. They are not professional advice and not manufacturer
instructions.

- **They may contain errors** or not match your engine, model, serial range or
  installation. Always check against your own engine, the manufacturer's
  documentation and, where in doubt, a qualified marine engineer.
- **Part numbers** are taken from parts manuals and can be superseded or vary by
  serial number. Confirm them with a dealer before ordering.
- **Chemicals and waste:** follow the product labels and safety data sheets, wear
  suitable protection, and dispose of coolant, chemicals and contaminated water
  according to your local regulations and your marina's rules.
- **Safety:** work on an engine that is off, cool and cannot be started, and on
  a boat that is secure.
- **Your responsibility:** you use these guides at your own risk. The author
  accepts no liability for any damage, injury, loss or environmental harm arising
  from their use.
- **Trademarks:** manufacturer and product names are used only to identify the
  equipment and products. These guides are not affiliated with or endorsed by
  any manufacturer.

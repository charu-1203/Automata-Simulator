\# Automata Simulator – DFA \& NFA Visualizer



A Python-based graphical simulator that allows users to create, visualize, and simulate \*\*Deterministic Finite Automata (DFA)\*\* and \*\*Nondeterministic Finite Automata (NFA)\*\*.



Built using Python and Tkinter, this project provides an interactive, JFLAP-style environment for understanding finite automata and how they process input strings.



\## Features



\- \*\*DFA and NFA Support:\*\* Create and simulate both types of finite automata.

\- \*\*Interactive State Creation:\*\* Add, move, rename, and delete states.

\- \*\*State Management:\*\* Set initial states and toggle accepting (final) states.

\- \*\*Transition Management:\*\* Create, edit, and delete transitions between states.

\- \*\*String Simulation:\*\* Enter input strings and observe how the automaton processes them.

\- \*\*Step-by-Step Animation:\*\* Visualize state transitions with Play, Pause, Step, Back, and Fast Run controls.

\- \*\*Accept/Reject Results:\*\* Get clear results indicating whether an input string is accepted or rejected.

\- \*\*Multiple Computation Branches:\*\* Observe parallel computation paths in NFA simulation.

\- \*\*Timeline Visualization:\*\* Track active states after each input symbol.

\- \*\*Built-in Examples:\*\* Explore predefined DFA and NFA examples.

\- \*\*Test Strings:\*\* Add and test multiple input strings.



\## Technologies Used



\- Python

\- Tkinter

\- Tkinter.ttk

\- Python Standard Library



\## Requirements



\- Python 3.x

\- Tkinter (usually included with standard Python installations)



No additional Python packages are required.



\## Installation and Setup



\*\*1. Clone the repository\*\*



```bash

git clone https://github.com/charu-1203/Automata-Simulator.git

```



\*\*2. Navigate to the project directory\*\*



```bash

cd Automata-Simulator

```



\*\*3. Run the simulator\*\*



```bash

python automata\_simulator.py

```



\## How to Use



1\. Launch the simulator.

2\. Select \*\*New blank DFA\*\* or \*\*New blank NFA\*\*.

3\. Use the Add State tool to create states on the canvas.

4\. Set the initial state.

5\. Mark accepting states using the Toggle Final tool.

6\. Add transitions by dragging from one state to another and entering transition symbols.

7\. Enter an input string.

8\. Click Load to prepare the simulation.

9\. Use Step, Back, Play, or Fast Run to observe the computation.

10\. Check the final ACCEPTED or REJECTED result.



\## Built-in Examples



The simulator includes examples such as:



\- DFA – Even number of a's

\- DFA – Contains substring ab

\- DFA – Binary number divisible by 3

\- DFA – Ends with 101

\- NFA – Ends with ab

\- NFA – Ends with 101

\- NFA – Third symbol from end is 1



\## Keyboard Shortcuts



| Key | Action |

|---|---|

| Right Arrow | Next simulation step |

| Left Arrow | Previous simulation step |

| Space | Play / Pause |

| F11 | Toggle Full Screen |

| Esc | Exit Full Screen |



\## Important Notes



\- DFA mode does not allow multiple transitions from the same state on the same input symbol.

\- NFA mode supports multiple possible transitions.

\- Each transition symbol must be a single character.

\- Empty (ε) transitions are not supported.



\## Project Repository



GitHub: https://github.com/charu-1203/Automata-Simulator



\---



\*\*Developed by:\*\* Charu Agarwal


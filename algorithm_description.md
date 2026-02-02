# Algorithm Description: Average-Based Dynamic Signal Timing

## 1. Overview
The proposed system enhances traffic signal control by implementing an **Average-Based Dynamic Signal Timing Algorithm**. This approach computes a single, dynamic green time value per vehicle based on the current traffic composition (e.g., proportion of buses vs. cars), rather than using fixed static extensions. This ensures that the signal timing adapts to the "heaviness" of the traffic queue, balancing efficiency and fairness.

## 2. Mathematical Formulation

### 2.1. Vehicle Weights
Assign specific time weights ($w_i$) to each vehicle class $i$, representing the estimated clearance time:

*   **Truck / Bus ($w_{bus}$):** 4.0 seconds
*   **Car ($w_{car}$):** 3.0 seconds
*   **Bike ($w_{bike}$):** 2.0 seconds

### 2.2. Green Time Calculation

The algorithm proceeds in four steps:

**Step 1: Compute Total Weighted Time ($T_{total}$)**
Sum the weighted contributions of all detected vehicles:
$$
T_{total} = \sum (n_i \times w_i)
$$
Where $n_i$ is the count of vehicles of type $i$.

**Step 2: Compute Total Vehicle Count ($N$)**
$$
N = \sum n_i
$$

**Step 3: Compute Average Time Per Vehicle ($k_{avg}$)**
Calculate the dynamic per-vehicle time extension:
$$
k_{avg} = \frac{T_{total}}{N}
$$
*(If $N=0$, then $k_{avg} = 0$)*

**Step 4: Compute Green Time ($G$)**
Apply the average time to the total count, added to the base green time:
$$
G = G_{base} + (k_{avg} \times N)
$$

Where:
*   $G_{base} = 15 \text{ seconds}$

### 2.3. Constraints
Resulting green time is bounded:
$$
G_{final} = \min(\max(G, 10), 60)
$$
($G_{min}=10s, G_{max}=60s$)

## 3. Priority Assignment
Priority is assigned to the direction with the **maximum computed Green Time** ($G_{final}$). This ensures the lane with the highest aggregate demand (considering both volume and vehicle size) is served first.

## 4. Numerical Example
Consider a **North Lane** with:
*   2 Buses ($n_{bus}=2, w_{bus}=4s$)
*   5 Cars ($n_{car}=5, w_{car}=3s$)
*   3 Bikes ($n_{bike}=3, w_{bike}=2s$)

**Step 1: Metric Calculation**
$$
T_{total} = (2 \times 4) + (5 \times 3) + (3 \times 2) = 8 + 15 + 6 = 29 \text{ seconds}
$$
$$
N = 2 + 5 + 3 = 10 \text{ vehicles}
$$

**Step 2: Average Time Computation**
$$
k_{avg} = \frac{29}{10} = 2.9 \text{ seconds/vehicle}
$$
*This means the traffic mix is "heavier" than a pure car queue (3s) but lighter than a bus queue (4s).*

**Step 3: Green Time Calculation**
$$
G = 15 + (2.9 \times 10) = 15 + 29 = 44 \text{ seconds}
$$

**Step 4: Constraints**
$$
G_{final} = \min(\max(44, 10), 60) = 44.0 \text{ seconds}
$$
The North Lane receives 44 seconds of green time. All vehicles effectively utilize the computed 2.9s average slot.

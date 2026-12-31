Failure case summary across all four datasets
## ArtVIP
- object name: Grey countertop oven
- subset name: `oven_2`
- run_id: `pl_bench_9536455d3a3340098dbf5eb4aa8b1588`
- cost: 2.08$
- time: 35 min 17 s
- failure picture: ![image](./pictures/oven_2_Art.png)
- failure analysis: According to the picture, the rack can penetrate through the door.  


## LightWheel
- object name: White Toaster Oven
- subset name: `ToasterOven064`
- run_id: `pl_bench_194ec27732e94d26aa5e4fa55bf742d1`
- cost: 3.578$
- time: 29 min 6 s
- failure picture: ![image](./pictures/ToasterOven_LW.png)
- failure analysis: According to the picture, the pendulum can penetrate through the door, which completely makes no sense.



## Stability
- object name: Wind-up pyramid metronome
- subset name: `42`
- run_id: `pl_bench_09e2d2cb9f094810a6c354e6d79e`
- cost: 4.294$
- time: 24 min 25 s
- failure picture: ![image](./pictures/Windup_metronome_Sta.png)
- failure analysis: According to the picture, the pendulum can penetrate through the cover even when the cover is closed.



## ABO-Mass
- object name: window air conditioner
- subset name: `B07Y2B738L`
- run_id: `pl_bench_6f6e59f51d364a0b9fd6725078ca`
- cost: 5.078$
- time: 33 min 49 s
- failure picture: ![image](./pictures/AirConditioner_ABO.png)
- failure analysis: The filter slide penetrate upwards through the main body, not physically plausible at all.
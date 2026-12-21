# Industrial program merge-input QA report (2026-12-21)

This report describes the supporting industrial-program coding dataset used as input to the merged 632-entry Rates & Programs Database.

- Industrial-program input records: **338** (324 coded, 0 awaiting coding, 14 excluded)
- Industrial-relevant records: **92** = **80 unique programs** (92 records coded)
- Industrial unique programs by region: West 29, Northeast/Mid-Atlantic 23, Southeast 12, Midwest/Central 8, Texas 8
- Program administrators: 105; states: 49

## Industrial-relevant records by region and coding status

| region                 |   coded |   All |
|:-----------------------|--------:|------:|
| Midwest/Central        |       8 |     8 |
| Northeast/Mid-Atlantic |      23 |    23 |
| Southeast              |      14 |    14 |
| Texas                  |       8 |     8 |
| West                   |      39 |    39 |
| All                    |      92 |    92 |

## Validation issues

- None

## Excluded records (team coding)

- IL | Ameren | Peak Time Rewards: Residential peak-time rebate; out of scope for the C&I/industrial sample.
- IN | NIPSCO | AC Cycling: Residential AC cycling program; closed.
- MI | Detroit Edison | Smart EV: EV managed charging; out of scope (as in LBNL).
- CT | Eversource | EV charging: EV managed charging; out of scope (as in LBNL).
- MA | National Grid | ConnectedSolutions C&I Demand Response (Targeted Dispatch / Daily Dispatch): Duplicate of existing LBNL records National Grid ConnectedSolutions- Daily Dispatch / Targeted Dispatch (MA statewide program). | The current National Grid page
- PA | Met-Ed (FirstEnergy Pennsylvania) | Commercial & Industrial Demand Response Program: Closed: Act 129 C&I DR program (CPower/EnerNOC) ran summers 2017-2020; page last modified Dec 6, 2021 and FirstEnergy PA's current business program list has no 
- FL | Florida Power & Light Company (FPL) | Commercial/Industrial Demand Reduction (CDR) Rider: Duplicate of existing LBNL record Florida Power & Light Commercial Demand Reduction (CDR rider). | Tariff rider (sheets 8.680-8.685, eff. Jan 1, 2026; credit co
- LA | Entergy NO | Multi-famlity DR: Residential multifamily DR; out of scope for the C&I/industrial sample.
- TX | CPS Energy (San Antonio) | My Business Rewards - Demand Response: Duplicate: actually CPS Energy My Business Rewards - Demand Response, coded under tx-centerpoint-energy-mybusiness-dr. CPS 'Demand Response - Large Commercial' 
- ID | Avista | Peak Time Rebate: Not an Idaho C&I DR program: Avista Peak Time Rebate is a two-year pilot (launched June 2024) for a limited number of Washington residential and small commercia
- ID | Rocky Mountain Power | Wattsmart Business Demand Response: Duplicate of existing records id-rocky-mountain-power-demand-response-advanced-dispatch-notice-program-automated-c-i-ci and id-rocky-mountain-power-demand-respo
- ID | Rocky Mt power |  Time of day: Residential time-of-day rate; a rate, not a DR program.
- OR | Pacific Power (PacifiCorp) | Wattsmart Business Demand Response: Duplicate of existing record pacific-power-wattsmart-business-demand-response-program (60-minute, 7-minute and real-time products; CA/WA records cite the same C
- OR | Portland General | EV charging: EV managed charging; out of scope (as in LBNL).

## Candidate de-duplication (review)

- Dropped duplicate (1.00): AZ | Salt River Project | SRP Business Demand Response Program  ==  Salt River Project | SRP Business Demand Response Program
- Dropped duplicate (1.00): CA | Los Angeles Department of Water & Power | Demand Response Program  ==  Los Angeles Department of Water & Power | Demand Response Program
- Dropped duplicate (1.00): CA | Pacific Gas & Electric | Automated Demand Response  ==  Pacific Gas & Electric | Automated Demand Response
- Dropped duplicate (1.00): CA | Pacific Power | Wattsmart Business Demand Response Program- 60 Minute Dispatch Notification Program  ==  Pacific Power | Wattsmart Business Demand Response Program- 60 Minute Dispatch Notification Program
- Dropped duplicate (1.00): CA | Pacific Power | Wattsmart Business Demand Response Program- 7 Minute Dispatch Notification Program  ==  Pacific Power | Wattsmart Business Demand Response Program- 7 Minute Dispatch Notification Program
- Dropped duplicate (1.00): CA | Pacific Power | Wattsmart Business Demand Response Program- Real-Time Dispatch Program  ==  Pacific Power | Wattsmart Business Demand Response Program- Real-Time Dispatch Program
- Dropped duplicate (0.99): CA | Sacramento Municipal Utilities District | Power Direct Automated Demand Response Program  ==  Sacramento Municipal Utility District | PowerDirect Automated Demand Response Program
- Dropped duplicate (1.00): CA | Southern California Edison | Capacity Bidding Program Elect  ==  Southern California Edison | Capacity Bidding Program Elect
- Dropped duplicate (1.00): FL | Florida Power & Light | Commercial Demand Reduction  ==  Florida Power & Light | Commercial Demand Reduction
- Dropped duplicate (0.83): FL | Gulf Power Company (now part of Florida Power and Light) | Commercial Demand Response  ==  Florida Power & Light | Commercial Demand Reduction
- Dropped duplicate (1.00): FL | Tampa Electric | Load Management - Extended Option  ==  Tampa Electric | Load Management- Extended Option
- Dropped duplicate (1.00): HI | Hawaiian Electric Company | Fast Demand Response  ==  Hawaiian Electric Company | Fast Demand Response
- Dropped duplicate (1.00): ID | Idaho Power | Flex Peak  ==  Idaho Power | Flex Peak
- Dropped duplicate (1.00): ID | Rocky Mountain Power | Demand Response- Real-Time Dispatch program  ==  Rocky Mountain Power | Demand Response- Real-Time Dispatch program
- Dropped duplicate (1.00): ID | Rocky Mountain Power | Demand Response- Advanced Dispatch Notice program  ==  Rocky Mountain Power | Demand Response- Advanced Dispatch Notice program
- Dropped duplicate (1.00): MA | Cape Light Compact | Connected Solutions Daily Dispatch  ==  Cape Light Compact | Commercial ConnectedSolutions- Daily Dispatch
- Dropped duplicate (1.00): MA | Cape Light Compact | Connected Solutions Targeted Dispatch  ==  Cape Light Compact | Commercial ConnectedSolutions- Targeted Dispatch
- Dropped duplicate (1.00): MA | Eversource | Connected Solutions Daily Dispatch  ==  Eversource | Demand Response ConnectedSolutions- Daily Dispatch
- Dropped duplicate (1.00): MA | Eversource | Connected Solutions Targeted Dispatch  ==  Eversource | Demand Response ConnectedSolutions- Targeted Dispatch
- Dropped duplicate (1.00): MA | National Grid | Connected Solutions - Daily Dispatch  ==  National Grid | ConnectedSolutions- Daily Dispatch
- Dropped duplicate (1.00): MA | National Grid | Connected Solutions - Targeted Dispatch  ==  National Grid | ConnectedSolutions- Targeted Dispatch
- Dropped duplicate (1.00): MA | Unitil | Connected Solutions - Daily Dispatch  ==  Unitil | Commercial ConnectedSolutions- Daily Dispatch
- Dropped duplicate (1.00): MA | Unitil | Connected Solutions - Targeted Dispatch  ==  Unitil | Commercial ConnectedSolutions- Targeted Dispatch
- Dropped duplicate (1.00): NC | Duke Energy Progress | Winter Bring Your Own KW  ==  Duke Energy Progress | EnergyWise Business Bring Your Own Winter kW
- Dropped duplicate (1.00): NH | Eversource | Large Business ConnectedSolutions- Targeted Dispatch  ==  Eversource | Large Business ConnectedSolutions- Targeted Dispatch
- Dropped duplicate (1.00): NH | Eversource | Large Business ConnectedSolutions- Daily Dispatch  ==  Eversource | Large Business ConnectedSolutions- Daily Dispatch
- Dropped duplicate (1.00): NH | Unitil | Connected Solutions Targeted Dispatch  ==  Unitil | ConnectedSolutions- Targeted Dispatch
- Dropped duplicate (0.93): NM | Public Service Company of New Mexico | PNM Power Saver for Business  ==  Public Service Company of New Mexico | PNM Power Saver - Business
- Dropped duplicate (1.00): NY | Consolidated Edison | Smart Usage Rewards for Aggregators or Direct Enrollees- Long Term Dynamic Load Management (AUTO-DLM)  ==  Consolidated Edison | Smart Usage Rewards for Aggregators or Direct Enrollees- Long Term Dynamic Load Management (AUTO-DLM)
- Dropped duplicate (1.00): OR | Idaho Power | Flex Peak  ==  Idaho Power | Flex Peak
- Dropped duplicate (1.00): OR | Portland General Electric Company | Energy Partner On Demand  ==  Portland General Electric Company | Energy Partner On Demand
- Dropped duplicate (1.00): RI | Rhode Island Energy | C & I Connected Solutions - Targeted Dispatch  ==  Rhode Island Energy | C&I ConnectedSolutions - Targeted Dispatch
- Dropped duplicate (1.00): RI | Rhode Island Energy | C & I Connected Solutions - Daily Dispatch  ==  Rhode Island Energy | C&I ConnectedSolutions - Daily Dispatch
- Dropped duplicate (1.00): SC | Duke Energy | Winter Bring Your Own kW  ==  Duke Energy Carolinas | Winter Bring Your Own kW
- Dropped duplicate (1.00): TX | Austin Energy | Commercial Demand Response - Fast DR  ==  Austin Energy | Commercial Demand Response - Fast DR
- Dropped duplicate (1.00): UT | Rocky Mountain Power | Demand Response- Real-Time Dispatch program  ==  Rocky Mountain Power | Demand Response- Real-Time Dispatch program
- Dropped duplicate (1.00): UT | Rocky Mountain Power | Demand Response- Advanced Dispatch Notice program  ==  Rocky Mountain Power | Demand Response- Advanced Dispatch Notice program
- Dropped duplicate (1.00): VA | Dominion Energy | Non-Residential Curtailment Program  ==  Dominion Energy | Non-Residential Curtailment Program
- Dropped duplicate (0.99): WA | Pacific Power | Wattsmart Business Demand Response Program- 60 Minute Dispatch Notification Progra  ==  Pacific Power | Wattsmart Business Demand Response Program- 60 Minute Dispatch Notification Program
- Dropped duplicate (1.00): WA | Pacific Power | Wattsmart Business Demand Response Program- 7 Minute Dispatch Notification Program  ==  Pacific Power | Wattsmart Business Demand Response Program- 7 Minute Dispatch Notification Program
- Dropped duplicate (1.00): WA | Pacific Power | Wattsmart Business Demand Response Program- Real-Time Dispatch Program  ==  Pacific Power | Wattsmart Business Demand Response Program- Real-Time Dispatch Program
- Dropped duplicate (1.00): WA | Puget Sound Energy | Flex C&I  ==  Puget Sound Energy | Flex C&I
- Dropped duplicate (1.00): WY | Rocky Mountain Power | Demand Response- Peak Management  ==  Rocky Mountain Power | Demand Response- Peak Management Program
- Dropped duplicate (1.00): WY | Rocky Mountain Power | Demand Response- Real-Time Dispatch program  ==  Rocky Mountain Power | Demand Response- Real-Time Dispatch program
- Dropped duplicate (1.00): WY | Rocky Mountain Power | Demand Response- Advanced Dispatch Notice program  ==  Rocky Mountain Power | Demand Response- Advanced Dispatch Notice program
- Dropped duplicate (0.79): HI | Hawaiian Electric | Power partnership program (large commercial DR program)  ==  Hawaiian Electric Company | Power Partnership Programs - Commercial battery
- Dropped duplicate (0.83): HI | Hawaiian Electric | Fast demand response program  ==  Hawaiian Electric Company | Fast Demand Response
- Dropped duplicate (0.96): HI | Hawaiian Electric | Energy Scout  ==  Hawaiian Electric Company | EnergyScout
- Dropped duplicate (1.00): ID | Idaho Power | Flex Peak  ==  Idaho Power | Flex Peak
- Dropped duplicate (1.00): CO | Xcel Energy | Aggregator virtual power plant  ==  Xcel Energy | Aggregator Virtual Power Plant Program
- Dropped candidate listed twice: OK | Oklahoma Gas and Electric | Business demand response

## URL attachment (review)

- URL attached (1.00): AZ SRP Business Demand Response Program -> SRP Business Demand Response Program
- URL attached (1.00): CA Demand Response Program -> Demand Response Program
- URL attached (1.00): CA Automated Demand Response -> Automated Demand Response
- URL attached (1.00): CA Wattsmart Business Demand Response Program- 60 Minute Dispatch Notification Program -> Wattsmart Business Demand Response Program- 60 Minute Dispatch Notification Program
- URL attached (1.00): CA Wattsmart Business Demand Response Program- 7 Minute Dispatch Notification Program -> Wattsmart Business Demand Response Program- 7 Minute Dispatch Notification Program
- URL attached (1.00): CA Wattsmart Business Demand Response Program- Real-Time Dispatch Program -> Wattsmart Business Demand Response Program- Real-Time Dispatch Program
- URL attached (0.99): CA Power Direct Automated Demand Response Program -> PowerDirect Automated Demand Response Program
- URL attached (1.00): CA Capacity Bidding Program Elect -> Capacity Bidding Program Elect
- URL attached (1.00): FL Commercial Demand Reduction -> Commercial Demand Reduction
- URL attached (0.83): FL Commercial Demand Response -> Commercial Demand Reduction
- URL attached (1.00): FL Load Management - Extended Option -> Load Management- Extended Option
- URL attached (1.00): HI Fast Demand Response -> Fast Demand Response
- URL attached (1.00): ID Flex Peak -> Flex Peak
- URL attached (1.00): ID Demand Response- Real-Time Dispatch program -> Demand Response- Real-Time Dispatch program
- URL attached (1.00): ID Demand Response- Advanced Dispatch Notice program -> Demand Response- Advanced Dispatch Notice program
- URL attached (1.00): MA Connected Solutions Daily Dispatch -> Commercial ConnectedSolutions- Daily Dispatch
- URL attached (1.00): MA Connected Solutions Targeted Dispatch -> Commercial ConnectedSolutions- Targeted Dispatch
- URL attached (1.00): MA Connected Solutions Daily Dispatch -> Demand Response ConnectedSolutions- Daily Dispatch
- URL attached (1.00): MA Connected Solutions Targeted Dispatch -> Demand Response ConnectedSolutions- Targeted Dispatch
- URL attached (1.00): MA Connected Solutions - Daily Dispatch -> ConnectedSolutions- Daily Dispatch
- URL attached (1.00): MA Connected Solutions - Targeted Dispatch -> ConnectedSolutions- Targeted Dispatch
- URL attached (1.00): MA Connected Solutions - Daily Dispatch -> Commercial ConnectedSolutions- Daily Dispatch
- URL attached (1.00): MA Connected Solutions - Targeted Dispatch -> Commercial ConnectedSolutions- Targeted Dispatch
- URL attached (1.00): NC Winter Bring Your Own KW -> EnergyWise Business Bring Your Own Winter kW
- URL attached (1.00): NH Large Business ConnectedSolutions- Targeted Dispatch -> Large Business ConnectedSolutions- Targeted Dispatch
- URL attached (1.00): NH Large Business ConnectedSolutions- Daily Dispatch -> Large Business ConnectedSolutions- Daily Dispatch
- URL attached (1.00): NH Connected Solutions Targeted Dispatch -> ConnectedSolutions- Targeted Dispatch
- URL attached (0.93): NM PNM Power Saver for Business -> PNM Power Saver - Business
- URL attached (1.00): NY Smart Usage Rewards for Aggregators or Direct Enrollees- Long Term Dynamic Load Management (AUTO-DLM) -> Smart Usage Rewards for Aggregators or Direct Enrollees- Long Term Dynamic Load Management (AUTO-DLM)
- URL attached (1.00): OR Flex Peak -> Flex Peak
- URL attached (1.00): OR Energy Partner On Demand -> Energy Partner On Demand
- URL attached (1.00): RI C & I Connected Solutions - Targeted Dispatch -> C&I ConnectedSolutions - Targeted Dispatch
- URL attached (1.00): RI C & I Connected Solutions - Daily Dispatch -> C&I ConnectedSolutions - Daily Dispatch
- URL attached (1.00): SC Winter Bring Your Own kW -> Winter Bring Your Own kW
- URL attached (1.00): TX Commercial Demand Response - Fast DR -> Commercial Demand Response - Fast DR
- URL attached (1.00): UT Demand Response- Real-Time Dispatch program -> Demand Response- Real-Time Dispatch program
- URL attached (1.00): UT Demand Response- Advanced Dispatch Notice program -> Demand Response- Advanced Dispatch Notice program
- URL attached (1.00): VA Non-Residential Curtailment Program -> Non-Residential Curtailment Program
- URL attached (0.99): WA Wattsmart Business Demand Response Program- 60 Minute Dispatch Notification Progra -> Wattsmart Business Demand Response Program- 60 Minute Dispatch Notification Program
- URL attached (1.00): WA Wattsmart Business Demand Response Program- 7 Minute Dispatch Notification Program -> Wattsmart Business Demand Response Program- 7 Minute Dispatch Notification Program
- URL attached (1.00): WA Wattsmart Business Demand Response Program- Real-Time Dispatch Program -> Wattsmart Business Demand Response Program- Real-Time Dispatch Program
- URL attached (1.00): WA Flex C&I -> Flex C&I
- URL attached (1.00): WY Demand Response- Peak Management -> Demand Response- Peak Management Program
- URL attached (1.00): WY Demand Response- Real-Time Dispatch program -> Demand Response- Real-Time Dispatch program
- URL attached (1.00): WY Demand Response- Advanced Dispatch Notice program -> Demand Response- Advanced Dispatch Notice program

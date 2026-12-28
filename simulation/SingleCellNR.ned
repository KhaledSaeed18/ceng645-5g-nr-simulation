//
// Single-cell 5G NR standalone network.
//
//   server <-> router <-> UPF <-> gNB ~~~ ue[0 .. numUe-1]
//
// The six extCell modules are the first tier of neighbour cells. They carry no
// traffic of their own and only add downlink inter-cell interference.
//
package ceng645;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth10G;
import inet.node.inet.Router;
import inet.node.inet.StandardHost;
import simu5g.common.binder.Binder;
import simu5g.common.carrierAggregation.CarrierAggregation;
import simu5g.nodes.ExtCell;
import simu5g.nodes.NR.NRUe;
import simu5g.nodes.NR.gNodeB;
import simu5g.nodes.Upf;
import simu5g.world.radio.LteChannelControl;

network SingleCellNR
{
    parameters:
        int numUe = default(15);
        int numExtCells = default(6);
        @display("bgb=1000,1000;bgg=100,1,grey95");

        // Drawing only: the coverage area is the 1000 m x 1000 m square at (0,0); the wired
        // side and the helpers sit outside it, where they do not cover any UE.
        @figure[wired](type=rectangle; pos=-1160,-60; size=1020,400; lineColor=#D3A94F; cornerRadius=20; fillColor=#F6ECE6; fillOpacity=0.8);
        @figure[helpers](type=rectangle; pos=-1160,840; size=950,560; lineColor=#B0B0B0; cornerRadius=20; fillColor=#F5F5F5; fillOpacity=0.8);
        @figure[submodules];
        @figure[wiredTitle](type=label; pos=-1140,-75; anchor=sw; font=,10,bold; color=#2A2522; text="Internet and 5G core (wired)");
        @figure[areaTitle](type=label; pos=0,-15; anchor=sw; font=,10,bold; color=#2A2522; text="Coverage area, 1000 m x 1000 m (radio)");
        @figure[helpersTitle](type=label; pos=-1140,825; anchor=sw; font=,10,bold; color=#2A2522; text="Simulator helpers (not real devices)");

    submodules:
        // Simulation-wide helpers
        channelControl: LteChannelControl {
            @display("p=-950,960;is=s");
        }
        configurator: Ipv4NetworkConfigurator {
            @display("p=-450,960;is=s");
        }
        binder: Binder {
            @display("p=-950,1230;is=s");
        }
        carrierAggregation: CarrierAggregation {
            @display("p=-450,1230;is=s");
        }

        // Wired side: remote application server and 5G core user plane
        server: StandardHost {
            @display("p=-1000,150;i=device/server");
        }
        router: Router {
            @display("p=-650,150;i=device/smallrouter");
        }
        upf: Upf {
            @display("p=-300,150");
        }

        // Radio access network
        gnb: gNodeB {
            @display("p=500,500;is=l");
        }
        ue[numUe]: NRUe {
            @display("p=600,600;is=s");
        }
        extCell[numExtCells]: ExtCell {
            @display("p=840,60;is=s");
        }

    connections:
        server.pppg++ <--> Eth10G <--> router.pppg++;
        router.pppg++ <--> Eth10G <--> upf.filterGate;
        upf.pppg++ <--> Eth10G <--> gnb.ppp;
}

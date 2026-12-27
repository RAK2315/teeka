import givesIn from "../../public/clips/gives_in.loud.json";
import holdsFirm from "../../public/clips/holds_firm.loud.json";
import { CALL1, CALL2 } from "../calls";
import { CallScene } from "../lib/CallScene";

export const Call1 = () => <CallScene call={CALL1} loud={givesIn} title="First try" stamp={{ text: "Gave in", colour: "#ff7a6b" }} />;
export const Call2 = () => <CallScene call={CALL2} loud={holdsFirm} title="Second try" stamp={{ text: "Held firm", colour: "#7fd0a3" }} zoom={3} />;

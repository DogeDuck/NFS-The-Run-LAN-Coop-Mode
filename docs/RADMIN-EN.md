# Play together over Radmin

[Deutsch](RADMIN-DE.md) · [Installation](../README-EN.md)

1. Install and open [Radmin VPN](https://www.radmin-vpn.com/) on every PC. The host creates a private network; guests join using the same network name and password. You can reuse an existing shared network. [Official help](https://www.radmin-vpn.com/help/).
2. Check that you can see each other online in Radmin. The host shares their **IPv4 address shown by Radmin**. Guests must use the host address, not their own address or the normal Wi-Fi address. Do not include private network passwords in the mod package.
3. Install the same mod test package on every PC. Start “The Run Co-op”. The host chooses **Host**; guests choose **Join** and enter the host IP without `:25200`.
4. As host, set the actual player count including yourself, so **2** for two people. Start the session in the lobby only after the full group has stayed the same for **12 seconds**. Only the host selects **THE RUN → Continue**.
5. Host and guest each choose a car and both click **Apply for the next race**. Keep both garage windows open. If you have changed cars several times, the host starts a normal stage or selects **Restart Event**. Keep the launcher open and avoid gas stations.

## If you cannot connect

- Everyone must play without the Italian Pack or everyone must install the complete v1.2.0. Mixed or incomplete installations block co-op. [Italian Pack](GARAGE-EN.md)

- Check that everyone is online in the same Radmin network, the host IP is correct and all PCs use the same mod build.
- If anyone joins or leaves, check the player count and wait another 12 seconds.
- The game uses **UDP 25200**. The garage sends guest selections to the host garage over **TCP 25211**, using the same host IP automatically.
- Windows Firewall must allow those connections over the Radmin network. If needed, the host uses **Allow partner through firewall** on the launcher page **Help and repair** for the individual guest's Radmin IP. Use the **guest IP** for that firewall rule, not the host IP. This targeted step requires administrator permissions; run it only if needed. Its current console messages are German.
- Router port forwarding is not needed for this shared Radmin route. Do not add broad port rules.

If a game crashes or loading stops, report which client was affected and what happened; do not start extra servers alongside the current session. See [README-EN.md](../README-EN.md) and `app\GAMEPLAY-STATUS.json` for build-specific limits. A 1–4 player limit in the launcher does not establish that four PCs have been tested successfully.

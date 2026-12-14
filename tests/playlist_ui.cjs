
const fs = require("fs"), vm = require("vm"), assert = require("assert");
class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.attributes = {}; this.handlers = {}; this.value = ""; this.disabled = false; }
  setAttribute(key, value) { this.attributes[key] = value; if (key === "disabled") this.disabled = true; if (key === "value") this.value = value; }
  append(...nodes) { this.children.push(...nodes); if (this.tag === "select" && !this.value) this.value = this.children[0]?.value || ""; }
  replaceChildren(...nodes) { this.children = nodes; }
  addEventListener(event, handler) { this.handlers[event] = handler; }
  querySelectorAll(tag) { return this.children.flatMap(node => node instanceof Element ? [...(node.tag === tag ? [node] : []), ...node.querySelectorAll(tag)] : []); }
}
const document = {createElement: tag => new Element(tag), createTextNode: text => String(text)};
const context = vm.createContext({document, Node: Element, URL, URLSearchParams, console, setTimeout, clearTimeout, location: {hash: ""}});
vm.runInContext(fs.readFileSync(process.argv[2], "utf8").replace(/\nstart\(\);\s*$/, ""), context);
vm.runInContext(`
  const calls = [];
  api = async (path, options) => {
    calls.push({path, body: options.body});
    return path === "/playlists/preview" ? {selected_rows: 200, total_rows: 9498, order: "newest_first", warnings: [], tracks: [{source_position: 42, artist: "Artist", title: "<script>not markup</script>", added_at: "2026-11-02T00:00:00Z"}]} : {request: {request_id: "request_test"}};
  };
  const testPromise = (async () => {
    const root = await playlistImport();
    const form = root.querySelectorAll("form")[0];
    const controls = [...root.querySelectorAll("input"), ...root.querySelectorAll("textarea"), ...root.querySelectorAll("select")];
    const get = id => controls.find(node => node.attributes.id === id);
    const save = root.querySelectorAll("button").find(node => node.children[0] === "Check against my music");
    if (!save.disabled) throw Error("Import must require preview");
    get("playlist-name").value = "Friday";
    get("playlist-text").value = "Artist - One";
    get("playlist-selection").value = "latest";
    await get("playlist-selection").handlers.change();
    if (get("playlist-count").disabled) throw Error("Latest count is disabled");
    await form.handlers.submit({preventDefault(){}});
    if (save.disabled || calls[0].body.latest !== 200) throw Error("Preview did not enable the reviewed selection");
    get("playlist-count").value = "100";
    get("playlist-count").handlers.input();
    if (!save.disabled) throw Error("Changing selection reused a stale preview");
    await form.handlers.submit({preventDefault(){}});
    await save.handlers.click();
    if (calls[2].body.latest !== 100 || location.hash !== "#/sets/request_test") throw Error("Imported the wrong selection");
    // Completed USB checks must render the drive as a DOM node, not coerce it to text.
    api = async () => ({track_count:4, local_files:4, with_bpm_and_key:4,
      import_recorded:true, usb_verified_at_last_check:true,
      usb_device:"/Volumes/DJ USB", desktop_supported:true});
    const crate = await crateWorkflow("collection_test");
    const textOf = node => node instanceof Node ? node.children.map(textOf).join("") : String(node);
    const usb = crate.querySelectorAll("li").find(node => textOf(node).includes("USB files checked"));
    if (!textOf(usb).includes(" on Volumes/DJ USB. Check again") || textOf(usb).includes("[object")) {
      throw Error("USB check did not display its drive name");
    }
    const drive = usb.querySelectorAll("span").find(node => node.attributes.title === "/Volumes/DJ USB");
    if (!drive) throw Error("USB drive lost its full path tooltip");
    location.hash = "#/smart-playlist";
    let submitted;
    api = async (path, options) => {
      if (path === "/playlists/smart/save") {
        submitted = options.body;
        return {collection_id: "collection_smart"};
      }
      if (path === "/playlists/smart/preview") {
        if (!options.body.descending || options.body.genre !== "House" || options.body.limit !== 20 ||
            "model" in options.body) throw Error("Wrong tempo filters");
        return {matched: 1, library_missing_bpm: 0, rules: options.body, preview_id: "resorted",
          tracks: [{artist: "DJ", title: "B", dj: {bpm: 125}, properties: {duration_seconds: 180}}]};
      }
      if (path !== "/playlists/smart/prompt" || options.body.model !== "my-model") throw Error("Wrong prompt");
      return {matched: 1, library_missing_bpm: 0, rules: {genre: "House", sort_by: "bpm", limit: 20, descending: false},
        tracks: [{artist: "DJ", title: "A", version: "", dj: {bpm: 120}}], preview_id: "reviewed"};
    };
    const smart = await smartPlaylist();
    const smartPrompt = smart.querySelectorAll("textarea")[0];
    const smartModel = smart.querySelectorAll("input")[0];
    const submit = () => smart.querySelectorAll("form")[0].handlers.submit({preventDefault(){}});
    smartPrompt.value = "Build a house warm-up"; smartModel.value = "my-model";
    await submit();
    if (smart.querySelectorAll("form").length !== 2) throw Error("Missing smart preview");
    smartPrompt.handlers.input();
    if (smart.querySelectorAll("form").length !== 1) throw Error("Stale smart preview");
    await submit();
    smart.querySelectorAll("input").find(node => node.attributes.id === "smart-name").value = "Warm-up";
    const prior = smart.querySelectorAll("form")[1];
    await smart.querySelectorAll("button").find(node => node.children[0] === "Fastest first").handlers.click();
    await prior.handlers.submit({preventDefault(){}});
    if (submitted || !smart.querySelectorAll("p").some(p => p.children[0] === "3:00 of music before transitions.")) {
      throw Error("Stale save or missing duration");
    }
    await smart.querySelectorAll("form")[1].handlers.submit({preventDefault(){}});
    if (submitted.preview_id !== "resorted" || !submitted.rules.descending || submitted.name !== "Warm-up" ||
        location.hash !== "#/collections/collection_smart") throw Error("Wrong smart crate saved");
    globalThis.crypto = {randomUUID: () => "fresh-scan"};
    const scans = [];
    api = async (path, options) => {
      if (path === "/ui/options") return {folder_picker: true};
      if (path === "/ui/folder") return {path: "/DJ Music"};
      if (path === "/roots" && !options) return {allowed_roots: []};
      scans.push([path, options.body]);
      return {state: "completed", outcome: "complete"};
    };
    const scan = await scanFolder();
    await scan.querySelectorAll("button")[0].handlers.click();
    if (scans.length) throw Error("Picking a folder must not start a scan");
    await scan.querySelectorAll("form")[0].handlers.submit({preventDefault(){}});
    if (scans[0][0] !== "/roots" || scans[0][1].paths[0] !== "/DJ Music" ||
        scans[1][0] !== "/scans" || scans[1][1].path !== "/DJ Music") throw Error("Wrong scan path");
    const deck = Node.prototype;
    deck.pause = function() { this.paused = true; };
    deck.play = async function() { this.paused = false; this.handlers.play(); };
    deck.showModal = function() {};
    deck.remove = function() {};
    deck.close = function() { this.handlers.close(); };
    document.body = new Node("body");
    globalThis.AbortController = class { signal = {}; abort() { this.signal.aborted = true; } };
    const released = [];
    globalThis.URL = {createObjectURL:x => x, revokeObjectURL:x => released.push(x)};
    api = async (path, options) => options.audio ? path :
      {sha256:"abcd", properties:{duration_seconds:180},dj:{bpm:120},locations:[]};
    const a = {asset_revision_id:"one", title:"Song"};
    const b = {asset_revision_id:"two", title:"Song",version:"Club remix"};
    listenTo(listenCandidates({accepted:a, candidates:[a, b]}));
    await new Promise(resolve => setTimeout(resolve, 0));
    const [one, two] = listening.querySelectorAll("audio");
    if (!one.src.endsWith("/one/audio") || !two.src.endsWith("/two/audio")) throw Error("Wrong audio");
    one.currentTime = 32;
    two.duration = 180;
    await one.play();
    await listening.querySelectorAll("button").filter(n => n.children[0] === "Switch here")[1].handlers.click();
    if (!one.paused || two.currentTime !== 32) throw Error("Deck switch lost position");
    listening.close();
    if (!two.paused || released.length !== 2) throw Error("Closing leaked audio");
    let confirmed;
    api = async (path, opts) => {
      if (path === "/prep/usb/status") return {state: "idle"};
      if (!opts) return {gigs: [], drives: ["Main","Backup"].map(id => ({id, path: id, free: 100000}))};
      confirmed = opts.body;
      return {state: "completed", result: {mode: "copy", source:"Main", destination:"Backup",
        new_files: 1, files:["one.mp3"], warnings:[], has_space:true, bytes_to_copy:1024,
        free_bytes:100000, reused_files:0, confirmation:"approved", applied:!!confirmed.confirmation}};
    };
    const tools = await usbPage();
    const pickDrive = id => tools.querySelectorAll("select").find(el => el.attributes.id === id);
    pickDrive("usb-source").value = "Main";
    pickDrive("usb-destination").value = "Main";
    const usbSubmit = () => tools.querySelectorAll("form")[0].handlers.submit({preventDefault(){}});
    await usbSubmit();
    if (confirmed) throw Error("Same-drive submit");
    pickDrive("usb-destination").value = "Backup";
    await usbSubmit();
    const write = () => tools.querySelectorAll("button").find(el => el.children[0] === "Write 1 file to Backup");
    if (!write() || confirmed.confirmation) throw Error("Transfer did not require review");
    pickDrive("usb-source").handlers.change();
    if (write()) throw Error("Confirmation persisted after changing drives");
    await usbSubmit();
    await write().handlers.click();
    if (write() || confirmed.confirmation !== "approved" || confirmed.destination !== "Backup") {
      throw Error("Did not apply the reviewed transfer");
    }
    let syncs = 0;
    api = async (path, opts) => {
      if (path === "/analysis/rekordbox" && opts.method === "POST") {
        syncs++;
        return {matched:1,ambiguous:0,unmatched:1};
      }
      return {tracks:[],total:0};
    };
    const localLibrary = await library();
    await localLibrary.querySelectorAll("button").find(b => b.children[0] === "Read rekordbox BPM and cues").handlers.click();
    if (syncs !== 1 || !textOf(localLibrary).includes("1 matched by filename")) throw Error("Analysis failed");
    deck.isConnected = true;
    deck.scrollIntoView = () => {};
    let custom;
    api = async (path, opts) => {
      if (path.endsWith("/edition")) {
        custom = opts.body;
        return {collection_id:"my-edits"};
      }
      if (path.endsWith("/audio")) return path;
      if (path.startsWith("/prep/revisions")) return {sha256:"abc123",properties:{},dj:{},locations:[]};
      return {name:"My set", revision:3, total_items:2, crate:{tracks:1,collection_id:"old",current:false},
        items:[{input:{artist:"DJ",title:"One"},state:"satisfied",position:1,item_id:"item1",accepted:a},
          {input:{artist:"DJ",title:"Song"},state:"missing",position:2,item_id:"item2",
            candidates:[{...b,identity_match:"different_version"}]}]};
    };
    const set = await requestDetail("request_test");
    if (!textOf(set).includes("Update crate")) throw Error("Wrong version reused because counts were equal");
    set.querySelectorAll("button").filter(el => el.children[0] === "Listen")[1].handlers.click();
    await new Promise(resolve => setTimeout(resolve, 0));
    const pick = listening.querySelectorAll("button").find(el => el.children[0] === "Use in separate crate");
    pick.handlers.click({currentTarget:pick});
    if (custom) throw Error("Picking an alternate should only stage it");
    await set.querySelectorAll("form")[0].handlers.submit({preventDefault(){}});
    if (custom.revision !== 3 || custom.alternates.item2 !== "two" ||
        location.hash !== "#/collections/my-edits") throw Error("Wrong alternate saved");
    state.token = "public-demo-only";
    const samples = [126, null, 124, 126, 130].map((bpm, i) => ({ title: "Tune " + i, dj: {bpm} }));
    const positions = rows => rows.map(row => samples.indexOf(row)).join();
    if (positions(tempoView(samples, "up")) !== "2,0,3,4,1" ||
        positions(tempoView(samples, "down")) !== "4,0,3,2,1" ||
        positions(tempoView(samples, "up", 124, 126)) !== "2,0,3" ||
        samples[0].dj.bpm !== 126 || samples[1].dj.bpm !== null) throw Error("Tempo order or range changed");
    api = async () => ({tracks:samples});
    const demo = await smartPlaylist();
    const [min, max] = demo.querySelectorAll("select");
    min.value = "126";
    max.value = "126";
    max.handlers.change();
    if (demo.querySelectorAll("tbody")[0].children.length !== 2 || textOf(demo).includes("File")) throw Error("Wrong demo results");
    min.value = "130";
    min.handlers.change();
    if (demo.querySelectorAll("tbody").length) throw Error("Inverted range left stale results");
    return "passed";
  })();
`, context);
vm.runInContext("testPromise", context).then(result => console.log(result)).catch(error => {console.error(error);process.exitCode=1;});

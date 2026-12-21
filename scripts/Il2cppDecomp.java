// Decompile IL2CPP methods by Cpp2IL RVA without Ghidra auto-analysis, and find direct callers.
// Args: <out.c> <targets.tsv: RVA<TAB>Name> <il2cpp-methods.tsv or -> <decomp|callers|both>
// RVA = Cpp2IL "RVA" = file offset in libil2cpp.so; mapped through the ELF load headers, so no image-base guessing.
//@category game-ripper
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.program.database.mem.AddressSourceInfo;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.symbol.SourceType;
import java.io.*;
import java.util.*;

public class Il2cppDecomp extends GhidraScript {
	TreeMap<Long, String> names = new TreeMap<>();
	Memory mem;

	Address toAddress(long off) {
		List<Address> l = mem.locateAddressesForFileOffset(off);
		return l.isEmpty() ? null : l.get(0);
	}

	long toOffset(Address a) {
		AddressSourceInfo i = mem.getAddressSourceInfo(a);
		return i == null ? -1 : i.getFileOffset();
	}

	String nameAt(long off) {
		Map.Entry<Long, String> e = names.floorEntry(off);
		if (e == null) return "?";
		return e.getKey() == off ? e.getValue() : e.getValue() + "+0x" + Long.toHexString(off - e.getKey());
	}

	Function ensureFunction(Address a, String name) throws Exception {
		Function f = getFunctionAt(a);
		if (f == null) {
			new DisassembleCommand(a, null, true).applyTo(currentProgram);
			new CreateFunctionCmd(a).applyTo(currentProgram);
			f = getFunctionAt(a);
		}
		else if (f.getBody().getNumAddresses() <= 1) {
			// Functions created by Il2CppInspector's script have a 1-byte body until disassembled.
			new DisassembleCommand(a, null, true).applyTo(currentProgram);
			CreateFunctionCmd.fixupFunctionBody(currentProgram, f, monitor);
		}
		if (f != null && name != null && f.getName().startsWith("FUN_")) {
			String n = name.replaceAll("[\\s<>,`'\"]", "_");
			try { f.setName(n, SourceType.USER_DEFINED); }
			catch (Exception ex) { try { f.setName(n + "_" + a, SourceType.USER_DEFINED); } catch (Exception ignored) { } }
		}
		return f;
	}

	public void run() throws Exception {
		String[] a = getScriptArgs();
		String mode = a.length > 3 ? a[3] : "decomp";
		mem = currentProgram.getMemory();
		if (!a[2].equals("-")) {
			try (BufferedReader r = new BufferedReader(new FileReader(a[2]))) {
				for (String line; (line = r.readLine()) != null; ) {
					String[] p = line.split("\t");
					if (p.length >= 2) names.putIfAbsent(Long.parseLong(p[0], 16), p[1]);
				}
			}
		}
		List<long[]> offs = new ArrayList<>();
		List<String> tnames = new ArrayList<>();
		try (BufferedReader r = new BufferedReader(new FileReader(a[1]))) {
			for (String line; (line = r.readLine()) != null; ) {
				String[] p = line.split("\t");
				if (p[0].isEmpty()) continue;
				offs.add(new long[] { Long.decode(p[0].startsWith("0x") ? p[0] : "0x" + p[0]) });
				tnames.add(p.length > 1 ? p[1] : "rva_" + p[0]);
			}
		}
		try (PrintWriter out = new PrintWriter(new FileWriter(a[0]))) {
			out.println("// " + currentProgram.getName() + "  " + currentProgram.getLanguageID() + "  image base " + currentProgram.getImageBase());
			if (!mode.equals("decomp")) callers(out, offs, tnames);
			if (!mode.equals("callers")) decompile(out, offs, tnames);
		}
		println("Il2cppDecomp: " + offs.size() + " targets -> " + a[0]);
	}

	void decompile(PrintWriter out, List<long[]> offs, List<String> tnames) throws Exception {
		List<Function> fs = new ArrayList<>();
		for (int i = 0; i < offs.size(); i++) {
			Address ad = toAddress(offs.get(i)[0]);
			fs.add(ad == null ? null : ensureFunction(ad, tnames.get(i)));
		}
		// Name direct callees from the method map so the pseudocode reads as C# calls.
		for (Function f : fs) {
			if (f == null) continue;
			for (Instruction ins : currentProgram.getListing().getInstructions(f.getBody(), true)) {
				if (!ins.getFlowType().isCall()) continue;
				for (Address t : ins.getFlows()) {
					String n = names.get(toOffset(t));
					if (n != null) ensureFunction(t, n);
				}
			}
		}
		DecompInterface d = new DecompInterface();
		d.openProgram(currentProgram);
		for (int i = 0; i < offs.size(); i++) {
			Function f = fs.get(i);
			out.println();
			out.println("// ===== " + tnames.get(i) + "  RVA 0x" + Long.toHexString(offs.get(i)[0]).toUpperCase()
				+ (f == null ? "" : "  @ " + f.getEntryPoint() + "  " + f.getBody().getNumAddresses() + " bytes"));
			if (f == null) { out.println("// no function at this offset"); continue; }
			DecompileResults r = d.decompileFunction(f, 120, monitor);
			if (!r.decompileCompleted()) { out.println("// decompile failed: " + r.getErrorMessage()); continue; }
			String c = r.getDecompiledFunction().getC();
			out.println(c);
			constants(out, c);
			out.flush();
		}
		d.dispose();
	}

	// Values behind DAT_/UNK_ globals (read-only constants hold the real formula numbers; writable ones are runtime state).
	void constants(PrintWriter out, String c) {
		java.util.regex.Matcher m = java.util.regex.Pattern.compile("\\b_?(?:DAT|UNK)_([0-9a-f]{6,16})\\b").matcher(c);
		TreeSet<Long> seen = new TreeSet<>();
		while (m.find()) seen.add(Long.parseUnsignedLong(m.group(1), 16));
		for (long v : seen) {
			try {
				Address ad = toAddr(v);
				MemoryBlock b = mem.getBlock(ad);
				if (b == null || !b.isInitialized()) continue;
				int i32 = mem.getInt(ad);
				long i64 = mem.getLong(ad);
				out.println(String.format("// const %s [%s%s]: i32 %d  f32 %s  i64 0x%x  f64 %s", ad, b.getName(), b.isWrite() ? ", writable" : "",
					i32, Float.intBitsToFloat(i32), i64, Double.longBitsToDouble(i64)));
			} catch (Exception ignored) { }
		}
	}

	// Direct BL/B call sites only (AArch64). Virtual, interface and delegate calls go through tables and are not found here.
	void callers(PrintWriter out, List<long[]> offs, List<String> tnames) throws Exception {
		if (!currentProgram.getLanguageID().getIdAsString().startsWith("AARCH64")) {
			out.println("// callers: only AArch64 (arm64-v8a) is supported");
			return;
		}
		Map<Long, Integer> want = new HashMap<>();
		List<List<String>> hits = new ArrayList<>();
		for (int i = 0; i < offs.size(); i++) {
			Address ad = toAddress(offs.get(i)[0]);
			hits.add(new ArrayList<>());
			if (ad != null) want.put(ad.getOffset(), i);
		}
		byte[] buf = new byte[1 << 20];
		for (MemoryBlock b : mem.getBlocks()) {
			if (!b.isExecute() || !b.isInitialized()) continue;
			long start = b.getStart().getOffset(), size = b.getSize();
			for (long pos = 0; pos < size; pos += buf.length) {
				int n = (int) Math.min(buf.length, size - pos);
				b.getBytes(b.getStart().add(pos), buf, 0, n);
				for (int k = 0; k + 3 < n; k += 4) {
					int w = (buf[k] & 0xff) | (buf[k + 1] & 0xff) << 8 | (buf[k + 2] & 0xff) << 16 | (buf[k + 3] & 0xff) << 24;
					int op = w & 0xFC000000;
					if (op != 0x94000000 && op != 0x14000000) continue;
					long pc = start + pos + k;
					long tgt = pc + (((long) (w << 6)) >> 4);
					Integer idx = want.get(tgt);
					if (idx == null) continue;
					long off = toOffset(b.getStart().add(pos + k));
					hits.get(idx).add((op == 0x94000000 ? "BL " : "B  ") + nameAt(off) + "  (site RVA 0x" + Long.toHexString(off).toUpperCase() + ")");
				}
			}
		}
		for (int i = 0; i < offs.size(); i++) {
			List<String> h = hits.get(i);
			out.println("// callers of " + tnames.get(i) + ": " + h.size() + " direct");
			for (int j = 0; j < Math.min(h.size(), 60); j++) out.println("//   " + h.get(j));
		}
	}
}

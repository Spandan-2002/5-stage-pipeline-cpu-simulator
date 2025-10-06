# RISC-V RV32I Processor Simulator

This project is a Python-based simulator for a 32-bit RISC-V (RV32I) processor. It implements two different architectures: a single-stage processor and a five-stage pipelined processor. The simulator reads machine code from an instruction memory file and initial data from a data memory file, executes the instructions, and generates detailed output files showing the state of the processor at each cycle, the final memory state, and performance metrics.

## How to Run

To run the simulator, you need to provide a directory containing the input files. The simulator will then process these files and generate the output in the same directory.

Use the following command to run the simulator:

```bash
python main.py --iodir <path_to_input_directory>
```

For example, if your input files are in a directory named `testcase0`, you would run:

```bash
python main.py --iodir testcase0
```

## File Structure

### Input Files

The simulator expects the following files to be present in the input directory (`--iodir`):

*   `imem.txt`: This file contains the instruction memory. Each line represents one byte of the instruction in binary format (8 bits). Since each RISC-V instruction is 32 bits (4 bytes), four consecutive lines represent a single instruction.
*   `dmem.txt`: This file contains the initial data memory. Similar to `imem.txt`, each line represents one byte in binary format.

### Output Files

After execution, the simulator will generate the following output files in the input directory:

*   **`SS_RFResult.txt` / `FS_RFResult.txt`**: These files contain the state of the register file after each cycle for the single-stage (`SS`) and five-stage (`FS`) cores, respectively.
*   **`StateResult_SS.txt` / `StateResult_FS.txt`**: These files log the state of the processor's pipeline registers and control signals after each cycle for both core types.
*   **`SS_DMEMResult.txt` / `FS_DMEMResult.txt`**: These files show the final state of the data memory for both cores after the simulation has completed.
*   **`PerformanceMetrics.txt`**: This file contains a summary of the performance for both the single-stage and five-stage processors, including the number of cycles, number of instructions, CPI (Cycles Per Instruction), and IPC (Instructions Per Cycle).
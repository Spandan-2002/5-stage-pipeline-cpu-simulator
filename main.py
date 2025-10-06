import os
import argparse

MemSize = 1000 # memory size, in reality, the memory size should be 2^32, but for this lab, for the space resaon, we keep it as this large number, but the memory is still 32-bit addressable.

def bindigits(n, bits):
    s = bin(n & int("1"*bits, 2))[2:]
    return ("{0:0>%s}" % (bits)).format(s)

def twosCom_binDec(bin, digit):
        while len(bin)<digit :
                bin = '0'+bin
        if bin[0] == '0':
                return int(bin, 2)
        else:
                return -1 * (int(''.join('1' if x == '0' else '0' for x in bin), 2) + 1)

class InsMem(object):
    def __init__(self, name, ioDir):
        self.id = name
        
        with open(os.path.join(ioDir,"imem.txt")) as im:
            self.IMem = [data.replace("\n", "") for data in im.readlines()]

    def readInstr(self, ReadAddress):
        #read instruction memory
        #return 32 bit hex val
        address=ReadAddress-ReadAddress%4
        return "".join(self.IMem[address:address+4])
          
class DataMem(object):
    def __init__(self, name, ioDir):
        self.id = name
        self.ioDir = ioDir
        with open(os.path.join(ioDir,"dmem.txt")) as dm:
            self.DMem = [data.replace("\n", "") for data in dm.readlines()]
        
      
        self.DMem.extend(['00000000' for i in range(MemSize-len(self.DMem))])
        

    def readDataMem(self, ReadAddress):
        #read data memory
        #return 32 bit hex val
        address=ReadAddress-ReadAddress%4
        return int("".join(self.DMem[address:address+4]),2)
        
    def writeDataMem(self, Address, WriteData):
        # write data into byte addressable memory
        WriteData=bindigits(WriteData,32)
        address=Address-Address%4
        # if len(self.DMem)<=address:
        #     for i in range(address-len(self.DMem)+4):
        #         self.DMem.append('00000000')
   
        for i in range(4):
            self.DMem[address+i]=WriteData[8*i:8*i+8]
     
        pass
                     
    def outputDataMem(self):
        resPath = os.path.join(self.ioDir,self.id + "_DMEMResult.txt")
        with open(resPath, "w") as rp:
            rp.writelines([str(data) + "\n" for data in self.DMem])

class RegisterFile(object):
    def __init__(self, ioDir):
        self.outputFile = ioDir + "RFResult.txt"
        self.Registers = ["".join(["0" for x in range(32)]) for i in range(32)]
    
    def readRF(self, Reg_addr):
        return int(self.Registers[Reg_addr],2)
     
    
    def writeRF(self, Reg_addr, Wrt_reg_data):
        if Reg_addr==0:
            return
        self.Registers[Reg_addr]=bindigits(Wrt_reg_data,32)
        pass
         
    def outputRF(self, cycle):
        op = ["-"*70+"\n", "State of RF after executing cycle:" + str(cycle) + "\n"]
        op.extend([str(val)+"\n" for val in self.Registers])
        if(cycle == 0): perm = "w"
        else: perm = "a"
        with open(self.outputFile, perm) as file:
            file.writelines(op)

class State(object):
    def __init__(self):
        self.IF = {"nop": True, "PC": 0}
        self.ID = {"nop": True, "Instr": 0}
        self.EX = {"nop": True, "Read_data1": 0, "Read_data2": 0, "Imm": 0, "Rs": 0, "Rt": 0, "dst_reg_addr": 0, "is_I_type": False, "mem_rd": 0, 
                   "mem_wrt": 0, "alu_op": 0, "wrt_enable": 0}
        self.MEM = {"nop": True, "ALUresult": 0, "Store_data": 0, "Rs": 0, "Rt": 0, "dst_reg_addr": 0, "mem_rd": 0, 
                   "mem_wrt": 0, "wrt_enable": 0}
        self.WB = {"nop": True, "wrt_data": 0, "Rs": 0, "Rt": 0, "dst_reg_addr": 0, "wrt_enable": 0}

class PipelineRegister(object):
    def __init__(self):
        self.IF_ID={"PC":0, "rawInstr":0}
        self.ID_EX={"PC":0, "instr":0, "rs":0 , "rt":0}
        self.EX_MEM={"PC":0, "instr":0,  "ALUresult": 0, "rt":0}
        self.MEM_WB={"PC":0, "instr":0,  "wrt_data": 0,"ALUresult": 0, "rt":0}




   
class hazards_check():
    def ex_hazard_src(self,pr:PipelineRegister,rs):
        return  pr.EX_MEM["instr"] and pr.EX_MEM["instr"]["reg_write"] and not pr.EX_MEM["instr"]["mem_rd"] and\
                pr.EX_MEM["instr"]["dst_reg_addr"]!=0 and \
                pr.EX_MEM["instr"]["dst_reg_addr"]==rs
    def mem_hazard_src(self,pr:PipelineRegister,rs): #run if ex_hazard_src not true
        return  pr.MEM_WB["instr"] and pr.MEM_WB["instr"]["reg_write"] and \
                pr.MEM_WB["instr"]["dst_reg_addr"]!=0 and \
                pr.MEM_WB["instr"]["dst_reg_addr"]==rs

    def load_hazard(self,pr:PipelineRegister,rs1,rs2):
        return pr.ID_EX["instr"] and pr.ID_EX["instr"]["mem_rd"] and \
                (pr.ID_EX["instr"]["dst_reg_addr"]==int(rs1,2) or pr.ID_EX["instr"]["dst_reg_addr"]==int(rs2,2))

    def reg_hazard_src(self,pr:PipelineRegister,rs):
        return rs!=0 and pr.MEM_WB["instr"] and pr.MEM_WB["instr"]["reg_write"] and pr.MEM_WB["instr"]["dst_reg_addr"]==rs

class Core(object):
    def __init__(self, ioDir, imem, dmem):
        self.myRF = RegisterFile(ioDir)
        self.cycle = 0
        self.halted = False
        self.ioDir = ioDir
        self.state = State()
        self.state.IF["nop"]=False
        self.p_reg=PipelineRegister()
        self.nextState = State()
        self.ext_imem = imem
        self.ext_dmem = dmem
        self.hazards_check=hazards_check()

class SingleStageCore(Core):
    def __init__(self, ioDir, imem, dmem):
        super(SingleStageCore, self).__init__(os.path.join(ioDir, "SS_"), imem, dmem)
        self.opFilePath = os.path.join(ioDir, "StateResult_SS.txt")  # ioDir + "\\StateResult_SS.txt"
    
    def instFetch(self):
       
        self.state.ID["Instr"]= self.ext_imem.readInstr(self.state.IF["PC"]) # check if function accessible by object
        reverse_inst=self.state.ID["Instr"][::-1]
        opcode=reverse_inst[0:7]
        if opcode=="1111111": #Halt instruction, how to handle in multiple??
            # self.p_reg.ID_EX["halt_addr"]=self.p_reg.IF_ID["PC"]
                self.nextState.IF["PC"]=self.state.IF["PC"]
                
                self.nextState.IF["nop"]=True
        else:
            self.nextState.IF["nop"]=False
            self.nextState.IF["PC"]=self.state.IF["PC"]+4
            self.state.ID["nop"]=False
       



    def instDecode(self):
        self.state.EX["nop"]=self.state.ID["nop"]

        if not self.state.ID["nop"]:
            reverse_inst=self.state.ID["Instr"][::-1]
            opcode=reverse_inst[0:7]
            if opcode=="1100110": #R-type instruction
                func7=reverse_inst[25:32][::-1]
                rs2=reverse_inst[20:25][::-1]
                rs1=reverse_inst[15:20][::-1]
                func3=reverse_inst[12:15][::-1]+func7[1]
                
                rd=reverse_inst[7:12][::-1]
                aluContol={"0000":"0010","0001":"0110","1110":"0000","1100":"0001","1000":"0011"}
                self.state.EX = {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": self.myRF.readRF(int(rs2,2)), "imm":"X","jump_pc": 0, "Rs": 0, "Rt": 0, 
                                            "dst_reg_addr": int(rd,2), "is_I_type": False, "mem_rd": 0, "alu_src":0, "alu_control":aluContol[func3],
                                        "mem_wrt": 0, "alu_op": "10", "reg_write": 1,"branch":0,"mem_to_reg":0}
                

            if opcode=="1100100": #I-type instruction
                imm=reverse_inst[20:32][::-1]
                rs1=reverse_inst[15:20][::-1]
                func3=reverse_inst[12:15][::-1]
                rd=reverse_inst[7:12][::-1]
                aluContol={"000":"0010","111":"0000","110":"0001","100":"0011"}
                self.state.EX = {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": 0, "imm": twosCom_binDec(imm,12), "jump_pc": 0, "Rs": 0, "Rt": 0, 
                                            "dst_reg_addr": int(rd,2), "is_I_type": True, "mem_rd": 0, "alu_src":1, "alu_control":aluContol[func3],
                                        "mem_wrt": 0, "alu_op": "00", "reg_write": 1,"branch":0,"mem_to_reg":0}
                
            if opcode=="1100000": #L-type instruction
                imm=reverse_inst[20:32][::-1]
                rs1=reverse_inst[15:20][::-1]
                funct3=reverse_inst[12:15][::-1]
                rd=reverse_inst[7:12][::-1]
                self.state.EX = {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": 0, "imm":twosCom_binDec(imm,12),"jump_pc": 0, "Rs": 0, "Rt": 0, 
                                            "dst_reg_addr": int(rd,2), "is_I_type": False, "mem_rd": 1, "alu_src":1, "alu_control":"0010",
                                        "mem_wrt": 0, "alu_op": "00", "reg_write": 1,"branch":0,"mem_to_reg":1}
                

            if opcode=="1111011": #J-type instruction #left   
                imm="0"+reverse_inst[21:31]+reverse_inst[20]+reverse_inst[12:20] +reverse_inst[31] #check
                imm=imm[::-1]
                rs1=reverse_inst[15:20][::-1]
                rd=reverse_inst[7:12][::-1]
                self.state.EX = {"nop": False, "Read_data1": self.state.IF['PC'], "Read_data2": 4, "jump_pc": twosCom_binDec(imm,21),"imm":"X",  "Rs": 0, "Rt": 0, 
                                            "dst_reg_addr": int(rd,2), "is_I_type": False, "mem_rd": 0, "alu_src":1, "alu_control":"0010","func3":"X",
                                        "mem_wrt": 0, "alu_op": "10", "reg_write": 1,"branch":1,"mem_to_reg":0}
                

            if opcode=="1100011": #B-type instruction
                imm="0"+reverse_inst[8:12]+reverse_inst[25:31]+reverse_inst[7]+reverse_inst[31]#check
                imm=imm[::-1]
                rs2=reverse_inst[20:25][::-1]
                rs1=reverse_inst[15:20][::-1]
                func3=reverse_inst[12:15][::-1]
                self.state.EX = {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": self.myRF.readRF(int(rs2,2)), "imm":"X","jump_pc": twosCom_binDec(imm,13), "Rs": 0, "Rt": 0, 
                                            "dst_reg_addr": "X", "is_I_type": False, "mem_rd": 0, "alu_src":0, "alu_control":"0110","func3":func3,
                                        "mem_wrt": 0, "alu_op": "01", "reg_write": 0,"branch":1,"mem_to_reg":"X"}
                

            if opcode=="1100010": #S-type instruction
                imm=reverse_inst[7:12]+reverse_inst[25:32]
                imm=imm[::-1]
                rs2=reverse_inst[20:25][::-1]
                rs1=reverse_inst[15:20][::-1]
                funct3=reverse_inst[12:15][::-1]
                self.state.EX = {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": self.myRF.readRF(int(rs2,2)), "imm":int(imm,2),"jump_pc": 0, "Rs": 0, "Rt": 0, 
                                            "dst_reg_addr": "X", "is_I_type": False, "mem_rd": 0, "alu_src":1,"alu_control":"0010",
                                        "mem_wrt": 1, "alu_op": "00", "reg_write": 0,"branch":0,"mem_to_reg":"X"}
                
                
            

            # if opcode=="1111111": #Halt instruction
            #     self.nextState.ID["nop"]=self.nextState.IF["nop"]=self.nextState.EX["nop"]=self.nextState.WB["nop"]=self.nextState.MEM["nop"]=True
            #     self.state.EX["nop"]=self.state.WB["nop"]=self.state.MEM["nop"]=True
        


    def instExecute(self):

        # don't ADD imm to read data 2, based on control signals cgange it
        # if I type. sign extend it before operation
        # then based on ALU control, do alu ops
        # in single cycle, the PC may be updated for the next state
        # check if so,ething negaTIVE and do 2's complement
        self.state.MEM["nop"]=self.state.EX["nop"]
        if not self.state.EX["nop"]:
            if self.state.EX["imm"]!="X":
                op2=self.state.EX["imm"]
            else: 
                op2= self.state.EX["Read_data2"]

            if self.state.EX["alu_control"]=="0010":#add
                self.state.MEM["ALUresult"]=self.state.EX["Read_data1"] + op2
            if self.state.EX["alu_control"]=="0110":#sub
                self.state.MEM["ALUresult"]=self.state.EX["Read_data1"] - op2
            if self.state.EX["alu_control"]=="0000":#and
                self.state.MEM["ALUresult"]=self.state.EX["Read_data1"] & op2
            if self.state.EX["alu_control"]=="0001":#or
                self.state.MEM["ALUresult"]=self.state.EX["Read_data1"] | op2
            if self.state.EX["alu_control"]=="0011":#xor
                self.state.MEM["ALUresult"]=self.state.EX["Read_data1"] ^ op2

            if self.state.EX["branch"]:
                if self.state.EX["func3"]=="000" and  self.state.MEM["ALUresult"]==0:
                    self.nextState.IF["PC"]=self.state.IF["PC"]+(self.state.EX["jump_pc"])
                    self.nextState.IF["nop"]=False
                    self.state.MEM["nop"]=True
                elif self.state.EX["func3"]=="001" and  self.state.MEM["ALUresult"]!=0:
                    self.nextState.IF["PC"]=self.state.IF["PC"]+(self.state.EX["jump_pc"])
                    self.nextState.IF["nop"]=False
                    self.state.MEM["nop"]=True

                elif self.state.EX["func3"]=="X" :
                    self.nextState.IF["nop"]=False
                    self.nextState.IF["PC"]=self.state.IF["PC"]+(self.state.EX["jump_pc"])

            self.state.MEM["mem_rd"]=self.state.EX["mem_rd"]
            self.state.MEM["mem_wrt"]=self.state.EX["mem_wrt"]
        
    
    def loadStore(self):
        # store inst, if memwrite = 1, store value at add(alu rsult) with value at Rs
        # load inst, if memread = 1, store value at address(alu result) at the write data input
        self.state.WB["nop"]=self.state.MEM["nop"]
        if not self.state.MEM["nop"]:
            if self.state.MEM["mem_wrt"]:
                writeData=self.state.EX["Read_data2"]
                writeAddress=self.state.MEM["ALUresult"]
                self.ext_dmem.writeDataMem(writeAddress,writeData)
            
            if self.state.MEM["mem_rd"]:
                # writeData=self.myRF.readRF(self.state.EX["Read_data2"])
                readAddress=self.state.MEM["ALUresult"]
                self.state.MEM["wrt_data"]=self.ext_dmem.readDataMem(readAddress)
            self.state.MEM["dst_reg_addr"]=self.state.EX["dst_reg_addr"]
                
            self.state.WB["reg_write"]=self.state.EX["reg_write"]
            self.state.WB["dst_reg_addr"]=self.state.MEM["dst_reg_addr"]
        else:
            self.state.WB["nop"]=True


    def writeBack(self):
        if not self.state.WB["nop"]:
            if self.state.WB["reg_write"]:
                Reg_addr=self.state.WB["dst_reg_addr"]
                if self.state.EX["mem_to_reg"]:
                    Wrt_reg_data= self.state.MEM["wrt_data"]
                else:
                    Wrt_reg_data=self.state.MEM["ALUresult"]

                self.myRF.writeRF(Reg_addr,Wrt_reg_data)


    def step(self):
        
        # Your implementation

        self.instFetch()
        self.instDecode()     
        self.instExecute()
        self.loadStore()
        self.writeBack()        
        
        if self.state.IF["nop"]:
            self.halted = True 
            
        self.myRF.outputRF(self.cycle) # dump RF
        self.printState(self.nextState, self.cycle) # print states after executing cycle 0, cycle 1, cycle 2 ... 
        self.state = self.nextState #The end of the cycle and updates the current state with the values calculated in this cycle
        self.nextState=State()
        self.cycle += 1

    def printState(self, state, cycle):
        printstate = ["-"*70+"\n", "State after executing cycle: " + str(cycle) + "\n"]
        printstate.append("IF.PC: " + str(state.IF["PC"]) + "\n")
        printstate.append("IF.nop: " + str(state.IF["nop"]) + "\n")
        
        if(cycle == 0): perm = "w"
        else: perm = "a"
        with open(self.opFilePath, perm) as wf:
            wf.writelines(printstate)

class FiveStageCore(Core):
    def __init__(self, ioDir, imem, dmem):

        super(FiveStageCore, self).__init__(os.path.join(ioDir, "FS_"), imem, dmem)
        self.opFilePath = os.path.join(ioDir, "StateResult_FS.txt")  # ioDir + "\\StateResult_SS.txt"

    def instFetch(self):
        self.nextState.ID["nop"]=self.state.IF["nop"]
      
        if not self.state.IF["nop"]:
            self.p_reg.IF_ID["rawInstr"]= self.ext_imem.readInstr(self.state.IF["PC"]) # check if function accessible by object
            self.p_reg.IF_ID["PC"]=self.state.IF["PC"]
            reverse_inst=self.p_reg.IF_ID["rawInstr"][::-1]
            
            opcode=reverse_inst[0:7]
            if opcode=="1111111": #Halt instruction, how to handle in multiple??
                self.nextState.ID["nop"]=self.state.IF["nop"]=True
            else:
                self.nextState.IF["nop"]=False
                self.nextState.IF["PC"]=self.state.IF["PC"]+4
                
            
                if self.hazards_check.load_hazard(self.p_reg,reverse_inst[15:20][::-1],reverse_inst[20:25][::-1]):
                    self.nextState.ID["nop"]=True
                    self.nextState.IF["PC"]=self.state.IF["PC"]


        
        # else:
        #     self.nextState.IF["PC"]=self.state.IF["PC"] #check this
        #     self.nextState.ID["nop"]=True
               
               



    def instDecode(self):
        self.nextState.EX["nop"]=self.state.ID["nop"]
        if not self.state.ID["nop"]:
            #reverse_inst=self.state.ID["Instr"][::-1]
            reverse_inst=self.p_reg.IF_ID["rawInstr"][::-1]
            self.p_reg.ID_EX["PC"]=self.p_reg.IF_ID["PC"]
            pc=self.p_reg.IF_ID["PC"]
            opcode=reverse_inst[0:7]

            

            if opcode=="1100110": #R-type instruction
                func7=reverse_inst[25:32][::-1]
                rs2=reverse_inst[20:25][::-1]
                rs1=reverse_inst[15:20][::-1]
                func3=reverse_inst[12:15][::-1]+func7[1]
                
                rd=reverse_inst[7:12][::-1]
                aluContol={"0000":"0010","0001":"0110","1110":"0000","1100":"0001","1000":"0011"}
                self.p_reg.ID_EX["instr"]= {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": self.myRF.readRF(int(rs2,2)), "imm":"X","jump_pc": 0, "Rs":int(rs1,2) , "Rt": int(rs2,2), 
                                            "dst_reg_addr": int(rd,2), "is_I_type": False, "mem_rd": 0, "alu_src":0, "alu_control":aluContol[func3],
                                        "mem_wrt": 0, "alu_op": "10", "reg_write": 1,"branch":0,"mem_to_reg":0}
                

            if opcode=="1100100": #I-type instruction
                imm=reverse_inst[20:32][::-1]
                rs1=reverse_inst[15:20][::-1]
                func3=reverse_inst[12:15][::-1]
                rd=reverse_inst[7:12][::-1]
                aluContol={"000":"0010","111":"0000","110":"0001","100":"0011"}
                self.p_reg.ID_EX["instr"] = {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": 0, "imm": twosCom_binDec(imm,12), "jump_pc": 0, "Rs": int(rs1,2), "Rt": 0, 
                                            "dst_reg_addr": int(rd,2), "is_I_type": True, "mem_rd": 0, "alu_src":1, "alu_control":aluContol[func3],
                                        "mem_wrt": 0, "alu_op": "00", "reg_write": 1,"branch":0,"mem_to_reg":0}
                

                
            if opcode=="1100000": #L-type instruction
                imm=reverse_inst[20:32][::-1]
                rs1=reverse_inst[15:20][::-1]
                func3=reverse_inst[12:15][::-1]
                rd=reverse_inst[7:12][::-1]
                self.p_reg.ID_EX["instr"] = {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": 0, "imm":twosCom_binDec(imm,12),"jump_pc": 0, "Rs": int(rs1,2), "Rt": 0, 
                                            "dst_reg_addr": int(rd,2), "is_I_type": False, "mem_rd": 1, "alu_src":1, "alu_control":"0010",
                                        "mem_wrt": 0, "alu_op": "00", "reg_write": 1,"branch":0,"mem_to_reg":1}
                #IF NOP
                #current if inst pass to next decode
                

            if opcode=="1111011": #J-type instruction #left   
                imm="0"+reverse_inst[21:31]+reverse_inst[20]+reverse_inst[12:20] +reverse_inst[31] #check
                imm=imm[::-1]
                rs1=reverse_inst[15:20][::-1]
                rd=reverse_inst[7:12][::-1]
                self.p_reg.ID_EX["instr"] = {"nop": False, "Read_data1": pc, "Read_data2": 4, "jump_pc": twosCom_binDec(imm,21),"imm":"X",  "Rs": 0, "Rt": 0, 
                                            "dst_reg_addr": int(rd,2), "is_I_type": False, "mem_rd": 0, "alu_src":1, "alu_control":"0010","func3":"X",
                                        "mem_wrt": 0, "alu_op": "10", "reg_write": 1,"branch":1,"mem_to_reg":0}
                

            if opcode=="1100011": #B-type instruction
                imm="0"+reverse_inst[8:12]+reverse_inst[25:31]+reverse_inst[7]+reverse_inst[31]#check
                imm=imm[::-1]
                rs2=reverse_inst[20:25][::-1]
                rs1=reverse_inst[15:20][::-1]
                func3=reverse_inst[12:15][::-1]
                self.p_reg.ID_EX["instr"] = {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": self.myRF.readRF(int(rs2,2)), "imm":"X","jump_pc": twosCom_binDec(imm,13), "Rs": int(rs1,2), "Rt": int(rs2,2), 
                                            "dst_reg_addr": "X", "is_I_type": False, "mem_rd": 0, "alu_src":0, "alu_control":"0110","func3":func3,
                                        "mem_wrt": 0, "alu_op": "01", "reg_write": 0,"branch":1,"mem_to_reg":"X"}
                

            if opcode=="1100010": #S-type instruction
                imm=reverse_inst[7:12]+reverse_inst[25:32]
                imm=imm[::-1]
                rs2=reverse_inst[20:25][::-1]
                rs1=reverse_inst[15:20][::-1]
                funct3=reverse_inst[12:15][::-1]
                self.p_reg.ID_EX["instr"]= {"nop": False, "Read_data1": self.myRF.readRF(int(rs1,2)), "Read_data2": self.myRF.readRF(int(rs2,2)), "imm":int(imm,2),"jump_pc": 0, "Rs": int(rs1,2), "Rt": int(rs2,2),
                                            "dst_reg_addr": "X", "is_I_type": False, "mem_rd": 0, "alu_src":1,"alu_control":"0010",
                                        "mem_wrt": 1, "alu_op": "00", "reg_write": 0,"branch":0,"mem_to_reg":"X"}
                
                
            

            # if opcode=="1111111": #Halt instruction, how to handle in multiple??
            #     self.p_reg.ID_EX["halt_addr"]=self.p_reg.IF_ID["PC"]
            #     self.nextState.EX["nop"]=self.nextState.ID["nop"]=self.state.IF["nop"]=True
            #     self.state.IF['PC']=pc
            
            # else:
               

            if self.hazards_check.reg_hazard_src(self.p_reg,self.p_reg.ID_EX["instr"]["Rs"]):
                    self.p_reg.ID_EX["instr"]["Read_data1"]=self.p_reg.MEM_WB["wrt_data"]
            
            if self.hazards_check.reg_hazard_src(self.p_reg,self.p_reg.ID_EX["instr"]["Rt"]):
                    self.p_reg.ID_EX["instr"]["Read_data2"]=self.p_reg.MEM_WB["wrt_data"]

            self.p_reg.ID_EX["Rs1"]=self.p_reg.ID_EX["instr"]["Rs"]######################## check #######
            self.p_reg.ID_EX["Rs2"]=self.p_reg.ID_EX["instr"]["Rt"]

            if self.hazards_check.ex_hazard_src(self.p_reg,self.p_reg.ID_EX["Rs1"]):
                self.p_reg.ID_EX["instr"]["Read_data1"] = self.p_reg.EX_MEM["ALUresult"]
            elif self.hazards_check.mem_hazard_src(self.p_reg,self.p_reg.ID_EX["Rs1"]):
                self.p_reg.ID_EX["instr"]["Read_data1"]=self.p_reg.MEM_WB["wrt_data"]



            if self.p_reg.ID_EX["instr"]["imm"]=="X":
                if self.hazards_check.ex_hazard_src(self.p_reg,self.p_reg.ID_EX["Rs2"]):
                    self.p_reg.ID_EX["instr"]["Read_data2"] = self.p_reg.EX_MEM["ALUresult"]
                elif self.hazards_check.mem_hazard_src(self.p_reg,self.p_reg.ID_EX["Rs2"]):
                    self.p_reg.ID_EX["instr"]["Read_data2"]=self.p_reg.MEM_WB["wrt_data"]

            # self.p_reg.ID_EX["Rs1"]=self.p_reg.ID_EX["instr"]["Rs"]######################## check #######
            # self.p_reg.ID_EX["Rs2"]=self.p_reg.ID_EX["instr"]["Rt"]

            if self.p_reg.ID_EX["instr"]["branch"]:
                if self.p_reg.ID_EX["instr"]["func3"]=="000" and  self.p_reg.ID_EX["instr"]["Read_data1"]-self.p_reg.ID_EX["instr"]["Read_data2"]==0:
                    self.nextState.IF["nop"]=False
                    self.nextState.IF["PC"]=pc+(self.p_reg.ID_EX["instr"]["jump_pc"])
                    self.state.IF["nop"]=self.nextState.EX["nop"]=self.nextState.ID["nop"]=True
                elif self.p_reg.ID_EX["instr"]["func3"]=="001" and  self.p_reg.ID_EX["instr"]["Read_data1"]-self.p_reg.ID_EX["instr"]["Read_data2"]!=0:
                    self.nextState.IF["nop"]=False
                    self.nextState.IF["PC"]=pc+(self.p_reg.ID_EX["instr"]["jump_pc"])
                    self.state.IF["nop"]=self.nextState.EX["nop"]=self.nextState.ID["nop"]=True
                elif self.p_reg.ID_EX["instr"]["func3"]=="X" :
                    self.nextState.IF["nop"]=False
                    self.nextState.IF["PC"]=pc+(self.p_reg.ID_EX["instr"]["jump_pc"])
                    self.state.IF["nop"]=self.nextState.ID["nop"]=True
                else:
                    self.nextState.EX["nop"]=True
        else:
            self.p_reg.ID_EX={"PC":0, "instr":0, "rs":0 , "rt":0}
        


    def instExecute(self):
        self.nextState.MEM["nop"]=self.state.EX["nop"]
        # don't ADD imm to read data 2, based on control signals cgange it
        # if I type. sign extend it before operation
        # then based on ALU control, do alu ops
        # in single cycle, the PC may be updated for the next state
        # check if so,ething negaTIVE and do 2's complement
        if not self.state.EX["nop"]:
            pc=self.p_reg.ID_EX["PC"]
            instr=self.p_reg.ID_EX["instr"]
            rs2=self.p_reg.ID_EX["Rs2"]
            self.state.EX=self.p_reg.ID_EX["instr"]

            # if self.hazards_check.ex_hazard_src(self.p_reg,self.p_reg.ID_EX["Rs1"]):
            #     self.state.EX["Read_data1"] = self.p_reg.EX_MEM["ALUresult"]
            # elif self.hazards_check.mem_hazard_src(self.p_reg,self.p_reg.ID_EX["Rs1"]):
            #     self.state.EX["Read_data1"]=self.p_reg.MEM_WB["wrt_data"]

            
        

            if self.state.EX["imm"]!="X":
                op2=self.state.EX["imm"]
            else:
                # if self.hazards_check.ex_hazard_src(self.p_reg,self.p_reg.ID_EX["Rs2"]):
                #     op2 = self.p_reg.EX_MEM["ALUresult"]
                # elif self.hazards_check.mem_hazard_src(self.p_reg,self.p_reg.ID_EX["Rs2"]):
                #     op2=self.p_reg.MEM_WB["wrt_data"]
                # else: 
                op2=self.state.EX["Read_data2"]
             
              
            if self.state.EX["alu_control"]=="0010":#add
                alu_result=self.state.EX["Read_data1"] + op2
            if self.state.EX["alu_control"]=="0110":#sub
                alu_result=self.state.EX["Read_data1"] - op2
            if self.state.EX["alu_control"]=="0000":#and
                alu_result=self.state.EX["Read_data1"] & op2
            if self.state.EX["alu_control"]=="0001":#or
                alu_result=self.state.EX["Read_data1"] | op2
            if self.state.EX["alu_control"]=="0011":#xor
                alu_result=self.state.EX["Read_data1"] ^ op2

           
            self.p_reg.EX_MEM["PC"]=pc
            self.p_reg.EX_MEM["instr"]=instr
            self.p_reg.EX_MEM["ALUresult"]=alu_result
            self.p_reg.EX_MEM["Rs2"]=rs2
        


        
    
    def loadStore(self):
        self.nextState.WB["nop"]=self.state.MEM["nop"]
        # store inst, if memwrite = 1, store value at add(alu rsult) with value at Rs
        # load inst, if memread = 1, store value at address(alu result) at the write data input
        if not self.state.MEM["nop"]:
            pc=self.p_reg.EX_MEM["PC"]
            instr=self.p_reg.EX_MEM["instr"]
            alu_result=self.p_reg.EX_MEM["ALUresult"]
            rs2=self.p_reg.EX_MEM["Rs2"]

            if instr["mem_wrt"]:
                writeData=self.myRF.readRF(rs2)
                writeAddress=alu_result
                self.ext_dmem.writeDataMem(writeAddress,writeData)
            
            if instr["mem_rd"]:
                # writeData=self.myRF.readRF(self.state.EX["Read_data2"])
                readAddress=alu_result
                mem_wrt_data=self.ext_dmem.readDataMem(readAddress)
            #self.state.MEM["dst_reg_addr"]=self.state.EX["dst_reg_addr"]

            if instr["mem_to_reg"]==1:
                self.p_reg.MEM_WB["wrt_data"]=mem_wrt_data
            else:
                self.p_reg.MEM_WB["wrt_data"]=alu_result

            self.p_reg.MEM_WB["PC"]=pc
            self.p_reg.MEM_WB["instr"]=instr

    def writeBack(self):
        if not self.state.WB["nop"]:
            instr=self.p_reg.MEM_WB["instr"]
            if instr["reg_write"]:
                Reg_addr=instr["dst_reg_addr"]
                Wrt_reg_data= self.p_reg.MEM_WB["wrt_data"]
                self.myRF.writeRF(Reg_addr,Wrt_reg_data)



    def step(self):
        # Your implementation
        # --------------------- WB stage ---------------------
        self.writeBack()
        
        
        # --------------------- MEM stage --------------------
        
        self.loadStore()
        
        # --------------------- EX stage ---------------------
        
        self.instExecute()
        
        # --------------------- ID stage ---------------------
        
        self.instDecode()
        
        # --------------------- IF stage ---------------------
        self.instFetch()
     
        if self.state.IF["nop"] and self.state.ID["nop"] and self.state.EX["nop"] and self.state.MEM["nop"] and self.state.WB["nop"]:
            self.halted = True
        
        self.myRF.outputRF(self.cycle) # dump RF
         # print states after executing cycle 0, cycle 1, cycle 2 ... 
        
        self.state = self.nextState #The end of the cycle and updates the current state with the values calculated in this cycle
        self.nextState=State()
        self.printState(self.p_reg, self.cycle, self.state)
        self.cycle += 1

    def printState(self, pstate, cycle, state):
        printstate = ["-"*70+"\n", "State after executing cycle: " + str(cycle) + "\n"]
        
        def format_binary(value, length=32):
            if value < 0:
                # Convert negative value to its two's complement representation
                value = (1 << length) + value

            return f"{value:0{length}b}"


        def convert_to_int(instr_str):
            if type(instr_str) == dict:
                print(instr_str)
                return 0
            if type(instr_str) == int:
                return instr_str
            if instr_str.startswith("0x"):
                return int(instr_str, 16)
            else:
                return int(instr_str, 2)
        
        alu_op_map = {
            'add': 0, 'sub': 1, 'xor': 2, 'or': 3, 'and': 4,
            'addi': 5, 'xori': 6, 'ori': 7, 'andi': 8, 'lw': 9,
            'sw': 10, 'beq': 11, 'bne': 12, 'jal': 13
        }

        printstate.append(f"IF.nop: {state.IF['nop']}\n")
        printstate.append(f"IF.PC: {state.IF['PC']}\n")
        printstate.append(f"ID.nop: {state.ID['nop']}\n")
        printstate.append(f"ID.Instr: {format_binary(convert_to_int(pstate.IF_ID['rawInstr']), 32)}\n")
        printstate.append(f"EX.nop: {state.EX['nop']}\n")
        printstate.append(f"EX.instr: {format_binary(convert_to_int(pstate.ID_EX['instr']), 32)}\n")
        printstate.append(f"EX.Read_data1: {format_binary(state.EX['Read_data1'])}\n")
        printstate.append(f"EX.Read_data2: {format_binary(state.EX['Read_data2'])}\n")
        printstate.append(f"EX.Imm: {format_binary(state.EX['Imm'], 12)}\n")
        
        printstate.append(f"EX.Rs: {format_binary(state.EX['Rs'], 5)}\n")
        printstate.append(f"EX.Rt: {format_binary(state.EX['Rt'], 5)}\n")
        printstate.append(f"EX.Wrt_reg_addr: {format_binary(state.EX['dst_reg_addr'], 5)}\n")
        printstate.append(f"EX.is_I_type: {int(state.EX['is_I_type'])}\n")
        printstate.append(f"EX.rd_mem: {state.EX['mem_rd']}\n")
        printstate.append(f"EX.wrt_mem: {state.EX['mem_wrt']}\n")
        printstate.append(f"EX.alu_op: {format_binary(alu_op_map.get(state.EX['alu_op'], 0), 2)}\n")
        try: 
            printstate.append(f"EX.wrt_enable: {state.EX['wrt_enable']}\n")
        except:
            printstate.append(f"EX.wrt_enable: 0\n")
        printstate.append(f"MEM.nop: {state.MEM['nop']}\n")
        printstate.append(f"MEM.ALUresult: {format_binary(state.MEM['ALUresult'])}\n")
        printstate.append(f"MEM.Store_data: {format_binary(state.MEM['Store_data'])}\n")
        printstate.append(f"MEM.Rs: {format_binary(state.MEM['Rs'], 5)}\n")
        printstate.append(f"MEM.Rt: {format_binary(state.MEM['Rt'], 5)}\n")
        printstate.append(f"MEM.Wrt_reg_addr: {format_binary(state.MEM['dst_reg_addr'], 5)}\n")
        printstate.append(f"MEM.rd_mem: {state.MEM['mem_rd']}\n")
        printstate.append(f"MEM.wrt_mem: {state.MEM['mem_wrt']}\n")
        printstate.append(f"MEM.wrt_enable: {state.MEM['wrt_enable']}\n")
        printstate.append(f"WB.nop: {state.WB['nop']}\n")
        printstate.append(f"WB.Wrt_data: {format_binary(state.WB['wrt_data'])}\n")
        printstate.append(f"WB.Rs: {format_binary(state.WB['Rs'], 5)}\n")
        printstate.append(f"WB.Rt: {format_binary(state.WB['Rt'], 5)}\n")
        printstate.append(f"WB.Wrt_reg_addr: {format_binary(state.WB['dst_reg_addr'], 5)}\n")
        printstate.append(f"WB.wrt_enable: {state.WB['wrt_enable']}\n")

        if cycle == 0: perm = "w"
        else: perm = "a"
        with open(self.opFilePath, perm) as wf:
            wf.writelines(printstate)

'''
class State(object):
    def __init__(self):
        self.IF = {"nop": True, "PC": 0}
        self.ID = {"nop": True, "Instr": 0}
        self.EX = {"nop": True, "Read_data1": 0, "Read_data2": 0, "Imm": 0, "Rs": 0, "Rt": 0, "dst_reg_addr": 0, "is_I_type": False, "mem_rd": 0, 
                   "mem_wrt": 0, "alu_op": 0, "wrt_enable": 0}
        self.MEM = {"nop": True, "ALUresult": 0, "Store_data": 0, "Rs": 0, "Rt": 0, "dst_reg_addr": 0, "mem_rd": 0, 
                   "mem_wrt": 0, "wrt_enable": 0}
        self.WB = {"nop": True, "wrt_data": 0, "Rs": 0, "Rt": 0, "dst_reg_addr": 0, "wrt_enable": 0}

class PipelineRegister(object):
    def __init__(self):
        self.IF_ID={"PC":0, "rawInstr":0}
        self.ID_EX={"PC":0, "instr":0, "rs":0 , "rt":0}
        self.EX_MEM={"PC":0, "instr":0,  "ALUresult": 0, "rt":0}
        self.MEM_WB={"PC":0, "instr":0,  "wrt_data": 0,"ALUresult": 0, "rt":0}
'''

if __name__ == "__main__":
     
    #parse arguments for input file location
    parser = argparse.ArgumentParser(description='RV32I processor')
    parser.add_argument('--iodir', default="/Users/spandanrout/Downloads/inputt/input/testcase0", type=str, help='Directory containing the input files.')
    args = parser.parse_args()

    ioDir = os.path.abspath(args.iodir)
    print("IO Directory:", ioDir)

    imem = InsMem("Imem", ioDir)
    dmem_ss = DataMem("SS", ioDir)
    dmem_fs = DataMem("FS", ioDir)
    
    ssCore = SingleStageCore(ioDir, imem, dmem_ss)
    fsCore = FiveStageCore(ioDir, imem, dmem_fs)

    while(True):
        if not ssCore.halted:
            ssCore.step()
        
        if not fsCore.halted:
            fsCore.step()

        if ssCore.halted and fsCore.halted:
            break
    
    # dump SS and FS data mem.
    dmem_ss.outputDataMem()
    dmem_fs.outputDataMem()

    # output performance metrics into a file
    def outputPerfMertrics(ioDir, ss_cycles, fs_cycles, instructions):
        perfPath = os.path.join(ioDir, "PerformanceMetrics.txt")
        metrics = open(perfPath, "w")
        metrics.write("Performance of Single Stage:\n")
        metrics.write("#Cycles -> {}\n".format(ss_cycles))
        metrics.write("#Instructions -> {}\n".format(instructions))
        metrics.write("CPI -> {}\n".format(ss_cycles/instructions))
        metrics.write("IPC -> {}\n".format(instructions/ss_cycles))

        metrics.write("\n")

        metrics.write("Performance of Five Stage:\n")
        metrics.write("#Cycles -> {}\n".format(fs_cycles))
        metrics.write("#Instructions -> {}\n".format(instructions))
        metrics.write("CPI -> {}\n".format(fs_cycles/instructions))
        metrics.write("IPC -> {}".format(instructions/fs_cycles))
    
    outputPerfMertrics(ioDir, ssCore.cycle, fsCore.cycle, ssCore.cycle - 1 )

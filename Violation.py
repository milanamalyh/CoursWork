class Violation:
    def __init__ (self, date: str, protocol_number: int, description: str):
        self.__date = None
        self.__protocol_number = None
        self.__description = None

        self.set_date(date)
        self.set_protocol_number(protocol_number)
        self.set_description(description) 
    
    def get_date(self) -> str:
        return self.__date
    
    def get_protocol_number(self) -> int:
        return self.__protocol_number

    def get_description(self) -> str:
        return self.__description    
    
    def get_all(self) -> set:
        return (self.__date, self.__protocol_number, self.__description)
    
    def set_date(self, date: str):
        self.__date = date.strip()

    def set_protocol_number(self, protocol_number: int):
        self.__protocol_number = protocol_number

    def set_description(self, description: str):
        self.__description = str(description).strip()

    def __str__(self):
        return f"{self.__date}: {self.__description}"
    
    def __repr__(self):
        return self.__str__()
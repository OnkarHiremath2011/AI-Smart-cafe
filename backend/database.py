import MySQLdb.cursors

class Database:
    def __init__(self, mysql):
        self.mysql = mysql
    
    def get_connection(self):
        return self.mysql.connection
    
    def get_cursor(self, dict_cursor=True):
        if dict_cursor:
            return self.mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        return self.mysql.connection.cursor()
    
    def execute(self, query, args=None):
        cursor = self.get_cursor()
        cursor.execute(query, args)
        self.mysql.connection.commit()
        return cursor
    
    def fetch_all(self, query, args=None):
        cursor = self.get_cursor()
        cursor.execute(query, args)
        return cursor.fetchall()
    
    def fetch_one(self, query, args=None):
        cursor = self.get_cursor()
        cursor.execute(query, args)
        return cursor.fetchone()
import functools
import logging
import os
import pathlib
import subprocess
import time

from utils.log_helper import create_logger


def _retry(count, ms_delay=1000, backoff=2):
    def deco_retry(f):

        @functools.wraps(f)
        def f_retry(*args, **kwargs):
            mtries = count
            mdelay = ms_delay / 1000.0
            while mtries > 1:
                try:
                    mtries -= 1
                    return f(*args, **kwargs)
                except:
                    time.sleep(mdelay)
                    mdelay *= backoff
                    logging.info('Retrying function[%s]...', f.__name__)
            return f(*args, **kwargs)

        return f_retry  # true decorator

    return deco_retry


class TosClient:

    def __init__(self, bucket="bamboo/bamboo", timeout=120):
        self.bucket = bucket
        self.timeout = timeout
        self.logger = create_logger("TOS")

    @_retry(count=2, ms_delay=60000, backoff=1)
    def _put_object_from_bin(self, obj, b_body):
        tos_file_addr = f"{self.bucket}/{obj}"
        mc_pipe_cmd = f"mc pipe {tos_file_addr}"
        subprocess.check_output([mc_pipe_cmd], input=b_body, text=False, shell=True, timeout=self.timeout)

    @_retry(count=2, ms_delay=60000, backoff=1)
    def _put_object_from_path(self, obj, path):
        tos_file_addr = f"{self.bucket}/{obj}"
        if os.path.isdir(path):
            # 如果是文件夹，保留-r参数
            mc_cp_cmd = f"mc cp -r {path} {tos_file_addr}"
        else:
            # 如果是文件，去掉-r参数
            mc_cp_cmd = f"mc cp {path} {tos_file_addr}"
        subprocess.check_output([mc_cp_cmd], shell=True, timeout=self.timeout)

    @_retry(count=2, ms_delay=60000, backoff=1)
    def _get_object_to_bin(self, obj):
        tos_file_addr = f"{self.bucket}/{obj}"
        mc_cat_cmd = f"mc cat {tos_file_addr}"
        b_body = subprocess.check_output([mc_cat_cmd], shell=True, timeout=self.timeout)
        return b_body

    @_retry(count=2, ms_delay=60000, backoff=1)
    def _get_object_to_path(self, obj, path):
        tos_file_addr = f"{self.bucket}/{obj}"
        mc_cp_cmd = f"mc cp -r {tos_file_addr} {path}"
        subprocess.check_output([mc_cp_cmd], shell=True, timeout=self.timeout)

    @_retry(count=2, ms_delay=60000, backoff=1)
    def _get_object_to_path_with_pattern(self, obj, path, pattern):
        tos_file_addr = f"{self.bucket}/{obj}"
        mc_cp_cmd = f"mc find {tos_file_addr} --name \"{pattern}\" --exec \"mc cp {{}} {path}\""
        subprocess.check_output([mc_cp_cmd], shell=True, timeout=self.timeout)

    @_retry(count=4, ms_delay=500)
    def _check_object_existed(self, obj):
        tos_file_addr = f"{self.bucket}/{obj}"
        mc_ls_cmd = f"mc ls {tos_file_addr} | wc -l"
        output = subprocess.check_output([mc_ls_cmd], shell=True, timeout=self.timeout)
        num_files = int(output.decode()[:-1])
        return num_files > 0

    def PutObjectToTos(self, obj, b_body):
        """
        :param obj: 对象标识
        :param b_body: 对象二进制
        :return: obj的桶内相对地址
        """
        try:
            self._put_object_from_bin(obj, b_body)
            return obj
        except Exception as e:
            self.logger.error(f"Failed to put object {obj}: {e}")
            raise e

    def PutFileToTos(self, obj, file_or_dir):
        """
        :param obj: 对象标识
        :param file_or_dir: 待上传的文件/目录
        :return: obj的桶内相对地址
        """
        if not os.path.exists(file_or_dir):
            self.logger.info(f"Path {file_or_dir} not exists")
            return ""
        try:
            self._put_object_from_path(obj, file_or_dir)
            return obj
        except Exception as e:
            self.logger.error(f"Failed to put file/dir {file_or_dir} to {obj}: {e}")
            raise e

    def GetObjectFromTos(self, obj):
        """
        :param obj: 对象key
        :param is_byted: 是否访问站内tos
        :return: 对象二进制
        """
        try:
            return self._get_object_to_bin(obj)
        except Exception as e:
            self.logger.error(f"Failed to get object {obj}: {e}")
            raise e

    def GetFileFromTos(self, obj, dir):
        """
        :param obj: 对象key
        :param dir: 存储到的目录, **不包含**文件名
        """
        try:
            pathlib.Path(dir).mkdir(parents=True, exist_ok=True)
            self._get_object_to_path(obj, dir)
        except Exception as e:
            self.logger.error(f"Failed to get object {obj} to dir {dir}: {e}")
            raise e

    def GetFileFromTosWithPattern(self, obj, dir, pattern):
        """
        :param obj: 对象key
        :param dir: 存储到的目录, **不包含**文件名
        :param pattern: 文件名匹配模式
        """
        try:
            pathlib.Path(dir).mkdir(parents=True, exist_ok=True)
            self._get_object_to_path_with_pattern(obj, dir, pattern)
        except Exception as e:
            self.logger.error(f"Failed to get object {obj} with pattern {pattern} to dir {dir}: {e}")
            raise e

    def CheckObjectExisted(self, obj):
        """
        :param obj: 对象key
        :param is_byted: 是否访问站内tos
        :return: True or False
        """
        try:
            return self._check_object_existed(obj)
        except Exception as e:
            self.logger.error(f"Failed to check existance of object {obj}: {e}")
            raise e

    def PresignUrl(self, obj, method="GET", expires=3600):
        """
        :param obj: 对象key
        :param method: 签名方法
        :param expires: 过期时间
        :return: 签名url
        """

        try:
            tos_file_addr = f"{self.bucket}/{obj}"
            mc_presign_cmd = f"mc share download {tos_file_addr}"
            return subprocess.check_output([mc_presign_cmd], shell=True, timeout=self.timeout).decode()
        except Exception as e:
            self.logger.error(f"Failed to presign url of object {obj}: {e}")
            raise e
